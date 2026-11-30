"""Render a full digest as Gmail-friendly HTML and a plain-text alternative.

Model output remains text. Only article records selected through ``source_ids``
can supply links; the renderer never turns model-supplied markup into HTML.
"""

from __future__ import annotations

import re

from datetime import datetime
from html import escape
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

RECIPIENT_FOOTER_SLOT = "<!--LEVYQUANT_RECIPIENT_FOOTER-->"

_LABELS = {
    "zh-CN": {
        "cutoff": "资料截止",
        "coverage": "资料覆盖提醒",
        "analysis": "编辑分析",
        "source": "来源",
        "missing_source": "来源链接缺失或待核实",
        "unavailable_link": "链接不可用",
        "source_count": "引用原文",
        "demo": "演示模板 / 非实时新闻 / 禁止发送",
        "unknown_mode": "运行模式未确认 / 禁止发送",
        "not_provided": "未提供",
        "empty": "本期没有可展示的内容。",
    },
    "en": {
        "cutoff": "Information cutoff",
        "coverage": "Coverage notice",
        "analysis": "Editorial analysis",
        "source": "Source",
        "missing_source": "Source link missing or unverified",
        "unavailable_link": "Link unavailable",
        "source_count": "Source articles",
        "demo": "DEMO TEMPLATE / NOT LIVE NEWS / DO NOT SEND",
        "unknown_mode": "MODE UNCONFIRMED / DO NOT SEND",
        "not_provided": "Not provided",
        "empty": "No items are available for this edition.",
    },
}


_ODDS_LABELS = {
    "en": {
        "heading": "FED RATE ODDS · PREDICTION MARKETS",
        "meeting": "FOMC decision · {date}",
        "outcome": "Outcome",
        "outcomes": {"cut_gt25": "Cut 50 bp or more", "cut25": "Cut 25 bp", "hold": "No change",
                     "hike25": "Hike 25 bp", "hike_gt25": "Hike 50 bp or more"},
        "note": ("Market-implied probabilities read from Kalshi and Polymarket at {time} "
                 "(midpoint of best bid and ask, or last trade). These are traders' prices, "
                 "not a Lévy Quant forecast or investment advice."),
    },
    "zh-CN": {
        "heading": "美联储利率预期 · 预测市场",
        "meeting": "议息决议 · {date}",
        "outcome": "结果",
        "outcomes": {"cut_gt25": "降息 50 个基点及以上", "cut25": "降息 25 个基点", "hold": "维持不变",
                     "hike25": "加息 25 个基点", "hike_gt25": "加息 50 个基点及以上"},
        "note": ("以上为 {time} 从 Kalshi 和 Polymarket 读取的市场隐含概率（最优买卖价中点，"
                 "或最近成交价）。这是交易者的报价，不是 Lévy Quant 的预测，也不构成投资建议。"),
    },
}
_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_COVERAGE_LABELS = {
    "en": {
        "heading": "RESEARCH · PREVIEW",
        "preview": "Private preview only: the edition subscribers receive does not include this column.",
        "tickers": "Coverage: {tickers}",
        "calendar": "Earnings and catalyst calendar",
        "upcoming": "Upcoming",
        "filed": "Filed in the last {days} days",
        "no_calendar": "No dated results announcements or filings in today's sources.",
        "industry": "Industry headlines",
        "no_industry": "No matching storage, AI-chip or cloud-compute headlines in today's sources.",
        "research": "New research",
        "no_research": "No new research entries in the last {days} days.",
        "rejected": "{count} research entr(ies) failed format checks and were skipped.",
        "gaps": "Unavailable today: {names}.",
        "statuses": {"published": "", "candidate": "Candidate finding"},
        "read_on_github": "Read on GitHub",
        "read_full": "Read the full note",
        "catalogs": "Full research catalogs: ",
        "note_research": "Research records, not investment advice.",
        "note": ("Dates are shown only when an SEC filing record or the company's own announcement states them; "
                 "headlines are shown as published. Read at {time}. Not investment advice."),
    },
    "zh-CN": {
        "heading": "研究 · 预览",
        "preview": "仅私下预览可见：订阅者收到的正式日报不含此栏目。",
        "tickers": "覆盖：{tickers}",
        "calendar": "财报与催化剂日历",
        "upcoming": "即将发生",
        "filed": "最近 {days} 天已提交",
        "no_calendar": "今天的来源里没有写明日期的业绩公告或文件。",
        "industry": "行业动态",
        "no_industry": "今天的来源里没有存储、AI 芯片或云算力相关标题。",
        "research": "新研究",
        "no_research": "最近 {days} 天没有新的研究条目。",
        "rejected": "有 {count} 条研究格式不合格，已跳过。",
        "gaps": "今天读取失败：{names}。",
        "statuses": {"published": "", "candidate": "候选结论"},
        "read_on_github": "在 GitHub 阅读",
        "read_full": "阅读全文",
        "catalogs": "完整研究目录：",
        "note_research": "研究记录，不构成投资建议。",
        "note": ("只有 SEC 文件记录或公司自己的公告写明的日期才会列出；标题照原文显示。读取时间 {time}。"
                 "不构成投资建议。"),
    },
}


def format_probability(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        return "—"
    if value < 0.01:
        return "<1%"
    if value > 0.99:
        return ">99%"
    return f"{round(value * 100)}%"


def _meeting_label(day: str, language: str) -> str:
    try:
        moment = datetime.strptime(day, "%Y-%m-%d")
    except (TypeError, ValueError):
        return ""
    if language == "zh-CN":
        return f"{moment.year}年{moment.month}月{moment.day}日"
    return f"{_MONTH_ABBR[moment.month - 1]} {moment.day}, {moment.year}"


def _render_fed_odds(snapshot: object, language: str) -> tuple[list[str], list[str]]:
    """Render deterministic venue quotes; no model text reaches this block."""
    if not isinstance(snapshot, dict):
        return [], []
    labels = _ODDS_LABELS[language]
    meetings = []
    for meeting in _records(snapshot.get("meetings")):
        date = _meeting_label(meeting.get("meeting_date"), language)
        rows = [row for row in _records(meeting.get("outcomes")) if row.get("key") in labels["outcomes"]]
        if date and rows:
            meetings.append((date, meeting, rows))
    if not meetings:
        return [], []
    cell = 'padding:5px 8px;border-bottom:1px solid #eceff1;font-size:13px;line-height:1.4;'
    html_parts = [
        '<tr data-digest-block="prediction-markets"><td style="padding:25px 0 8px;border-bottom:1px solid #dadce0;">'
        '<h2 style="margin:0;font-size:16px;line-height:1.4;font-weight:700;'
        f'letter-spacing:0.25px;">{_html(labels["heading"])}</h2></td></tr><tr><td style="padding:4px 0 0;">'
    ]
    text_parts = [labels["heading"], "-" * 36]
    for date, meeting, rows in meetings:
        title = labels["meeting"].format(date=date)
        venues = []
        for name, key in (("Kalshi", "kalshi_url"), ("Polymarket", "polymarket_url")):
            url = _safe_url(meeting.get(key))
            venues.append((name, url))
        header = "".join(
            f'<th align="right" style="{cell}font-weight:700;">'
            + (f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
               f'style="color:#1a73e8;text-decoration:underline;">{name}</a>' if url else name)
            + '</th>' for name, url in venues)
        html_parts.append(
            f'<p style="margin:12px 0 4px;font-size:14px;font-weight:bold;">{_html(title)}</p>'
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            'style="border-collapse:collapse;width:100%;max-width:480px;">'
            f'<tr><th align="left" style="{cell}font-weight:700;">{_html(labels["outcome"])}</th>{header}</tr>'
        )
        text_parts.append(f"- {title}")
        for row in rows:
            name = labels["outcomes"][row["key"]]
            kalshi, polymarket = format_probability(row.get("kalshi")), format_probability(row.get("polymarket"))
            html_parts.append(
                f'<tr><td style="{cell}">{_html(name)}</td>'
                f'<td align="right" style="{cell}">{_html(kalshi)}</td>'
                f'<td align="right" style="{cell}">{_html(polymarket)}</td></tr>'
            )
            text_parts.append(f"  {name}: Kalshi {kalshi} · Polymarket {polymarket}")
        html_parts.append('</table>')
        text_parts.extend(f"  {name}: {url}" for name, url in venues if url)
    note = labels["note"].format(time=format_new_york_time(snapshot.get("as_of")))
    html_parts.append(f'<p style="margin:8px 0 6px;color:#5f6368;font-size:12px;line-height:1.6;">{_html(note)}</p></td></tr>')
    text_parts.extend([note, ""])
    return html_parts, text_parts


_ANNOUNCEMENT_LABELS = {
    "en": {"heading": "NEW AT LÉVY QUANT", "scheduled": "Preview only: scheduled for the {date} edition."},
    "zh-CN": {"heading": "Lévy Quant 新上线", "scheduled": "仅预览可见：计划在 {date} 那一期刊出。"},
}


_KEY_DATE_LABELS = {
    "en": {
        "heading": "KEY DATES · NEXT 30 DAYS", "next": "Next key date",
        "tiers": {1: "Can move the whole market", 2: "Secondary, could surprise", 3: "Usually ignorable"},
        "why": "Why it matters (editorial)", "this_month": "This month (editorial)", "editor": "Editor's view",
        "tentative": "tentative", "today": "today", "tomorrow": "tomorrow", "in_days": "in {days} days",
        "note": ("Dates come from official schedules (Federal Reserve, BLS, BEA, SEC filing rules) and company "
                 "announcements; tentative dates are estimates. Market quotes are traders' prices on Kalshi. "
                 "Rankings, “why it matters” and notes are Lévy Quant editorial views, not investment advice."),
    },
    "zh-CN": {
        "heading": "关键日期 · 未来 30 天", "next": "下一个关键日期",
        "tiers": {1: "可能改变大盘方向", 2: "次一级，但可能出意外", 3: "基本可以不看"},
        "why": "为什么重要（编辑观点）", "this_month": "本月看点（编辑观点）", "editor": "编辑总评",
        "tentative": "待定", "today": "今天", "tomorrow": "明天", "in_days": "还有 {days} 天",
        "note": ("日期来自官方日程（美联储、BLS、BEA、SEC 提交规则）和公司公告；待定日期为估算。市场报价是 Kalshi "
                 "上交易者的价格。排序、“为什么重要”和看点都是 Lévy Quant 的编辑观点，不构成投资建议。"),
    },
}
_WEEKDAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_WEEKDAYS_ZH = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")


def _key_date_label(day: str, time: object, language: str) -> str:
    try:
        moment = datetime.strptime(day, "%Y-%m-%d")
    except (TypeError, ValueError):
        return ""
    clock = time if isinstance(time, str) and len(time) == 5 else ""
    if language == "zh-CN":
        return f"{moment.month}月{moment.day}日（{_WEEKDAYS_ZH[moment.weekday()]}）" + (f" {clock}" if clock else "")
    return (f"{_WEEKDAYS_EN[moment.weekday()]}, {_MONTH_ABBR[moment.month - 1]} {moment.day}"
            + (f" · {clock} ET" if clock else ""))


_SHORT_LABELS = {
    "en": {"fomc": "FOMC", "cpi": "CPI", "nfp": "Jobs", "pce": "PCE", "gdp": "GDP", "ppi": "PPI",
           "jolts": "JOLTS", "funding": "Funding", "lockup": "Lock-up", "earnings": "results"},
    "zh-CN": {"fomc": "议息", "cpi": "CPI", "nfp": "非农", "pce": "PCE", "gdp": "GDP", "ppi": "PPI",
              "jolts": "职位空缺", "funding": "拨款到期", "lockup": "解禁", "earnings": "财报"},
}
_GRID_DAYS = {"en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
              "zh-CN": ("一", "二", "三", "四", "五", "六", "日")}


def _short_label(row: dict, language: str) -> str:
    """A few characters for a calendar cell; the list below carries the full title."""
    labels = _SHORT_LABELS[language]
    category = row.get("category")
    tickers = [ticker for ticker in row.get("tickers") or [] if isinstance(ticker, str)]
    if category == "sec_filing":
        form = "10-K" if "10-K" in _text(row.get("title_en")) else "10-Q"
        return f"{tickers[0]} {form}" if tickers else form
    if category == "earnings" and tickers:
        return f"{tickers[0]} {labels['earnings']}"
    if category in labels and category != "earnings":
        return labels[category]
    title = _text(row.get("title_zh" if language == "zh-CN" else "title_en")) or _text(row.get("title_en"))
    return title if len(title) <= 14 else title[:13] + "…"


def _render_month_grid(block: dict, rows: list[dict], language: str) -> tuple[list[str], list[str]]:
    """Email-safe month calendar (plain table, inline styles) for the block's month."""
    import calendar as _calendar
    try:
        year, month = map(int, str(block.get("month")).split("-"))
        today = datetime.strptime(block.get("today"), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return [], []
    by_day: dict[int, list[dict]] = {}
    for row in rows:
        try:
            day = datetime.strptime(row["date"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            continue
        if (day.year, day.month) == (year, month):
            by_day.setdefault(day.day, []).append(row)
    title = f"{year}年{month}月" if language == "zh-CN" else f"{_MONTH_ABBR[month - 1]} {year}"
    cell = "width:14.28%;vertical-align:top;border:1px solid #e3e6ea;padding:4px 4px 6px;height:58px;"
    html = ['<p style="margin:12px 0 6px;font-size:14px;font-weight:700;">' + _html(title) + '</p>'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            'style="width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px;line-height:1.35;">'
            '<tr>' + "".join(f'<th style="padding:4px 0;color:#5f6368;font-weight:700;text-align:center;">{_html(name)}</th>'
                             for name in _GRID_DAYS[language]) + '</tr>']
    text = [title]
    for week in _calendar.Calendar(firstweekday=0).monthdayscalendar(year, month):
        html.append("<tr>")
        for index, day in enumerate(week):
            if not day:
                html.append(f'<td style="{cell}background-color:#fafafa;"></td>')
                continue
            is_today = (year, month, day) == (today.year, today.month, today.day)
            weekend = index >= 5
            style = cell + ("border:2px solid #1a3d7c;" if is_today else "") + ("background-color:#fafafa;" if weekend else "")
            parts = [f'<div style="color:{"#1a3d7c" if is_today else "#5f6368"};font-weight:{"700" if is_today else "400"};">{day}</div>']
            for row in sorted(by_day.get(day, []), key=lambda item: (item.get("importance", 3), item.get("time") or "99:99")):
                label = _short_label(row, language)
                importance = row.get("importance")
                if importance == 1:
                    chip = "background-color:#fdf0d5;color:#5a3a00;font-weight:700;"
                elif importance == 2:
                    chip = "background-color:#eef2f8;color:#1f2d44;"
                else:
                    chip = "color:#80868b;"
                parts.append(f'<div style="margin-top:2px;padding:1px 3px;border-radius:2px;{chip}">{_html(label)}</div>')
                text.append(f"  {month}/{day} {label}")
            html.append(f'<td style="{style}">' + "".join(parts) + "</td>")
        html.append("</tr>")
    html.append("</table>")
    legend = (("can move the whole market", "secondary", "usually ignorable", "outlined: today") if language == "en"
              else ("可能改变大盘方向", "次一级", "基本可以不看", "粗框：今天"))
    html.append('<p style="margin:6px 0 0;font-size:11px;color:#5f6368;">'
                f'<span style="padding:0 4px;background-color:#fdf0d5;color:#5a3a00;font-weight:700;">{_html(legend[0])}</span> '
                f'<span style="padding:0 4px;background-color:#eef2f8;color:#1f2d44;">{_html(legend[1])}</span> '
                f'<span style="padding:0 4px;color:#80868b;">{_html(legend[2])}</span> · {_html(legend[3])}</p>')
    return html, []  # the plain-text list below already names every date


def _render_key_dates(block: dict, language: str) -> tuple[list[str], list[str]]:
    """Deterministic key-dates block: official dates, venue quotes, labelled editorial text."""
    labels = _KEY_DATE_LABELS[language]
    suffix = "zh" if language == "zh-CN" else "en"
    rows = [row for row in _records(block.get("events")) if row.get("importance") in (1, 2, 3)]
    if not rows:
        return [], []
    link_style = "color:#1a73e8;text-decoration:underline;"

    def title_of(row):
        return _text(row.get(f"title_{suffix}")) or _text(row.get("title_en"))

    if block.get("mode") == "next":
        row = rows[0]
        try:
            days = (datetime.strptime(row["date"], "%Y-%m-%d") - datetime.strptime(block.get("today"), "%Y-%m-%d")).days
        except (TypeError, ValueError, KeyError):
            return [], []
        when = labels["today"] if days == 0 else labels["tomorrow"] if days == 1 else labels["in_days"].format(days=days)
        line = f'{labels["next"]}: {_key_date_label(row["date"], row.get("time"), language)} · {title_of(row)} ({when})'
        url = _safe_url(row.get("source_url"))
        tail = (f' <a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" style="{link_style}">↗</a>'
                if url else "")
        return ([f'<tr data-digest-block="key-dates-next"><td style="padding:8px 12px;background-color:#fbf6ea;'
                 f'border-left:3px solid #b07a12;font-size:13px;line-height:1.5;">{_html(line)}{tail}</td></tr>'],
                [line, ""])

    html_parts = ['<tr data-digest-block="key-dates"><td style="padding:25px 0 8px;border-bottom:1px solid #dadce0;">'
                  '<h2 style="margin:0;font-size:16px;line-height:1.4;font-weight:700;letter-spacing:0.25px;">'
                  f'{_html(labels["heading"])}</h2></td></tr><tr><td style="padding:4px 0 0;">']
    text_parts = [labels["heading"], "-" * 36]
    grid_html, grid_text = _render_month_grid(block, rows, language)
    html_parts.extend(grid_html)
    text_parts.extend(grid_text)
    note = _text((block.get("note") or {}).get(suffix)) if isinstance(block.get("note"), dict) else ""
    if note:
        html_parts.append('<p style="margin:10px 0;padding:10px 12px;background-color:#fbf6ea;font-size:14px;line-height:1.6;">'
                          f'<strong>{_html(labels["editor"])}:</strong> {_html(note)}</p>')
        text_parts.extend([f'{labels["editor"]}: {note}', ""])
    for tier in (1, 2, 3):
        tier_rows = [row for row in rows if row.get("importance") == tier]
        if not tier_rows:
            continue
        heading = f'{tier}. {labels["tiers"][tier]}' if language == "en" else f'{tier}．{labels["tiers"][tier]}'
        html_parts.append(f'<p style="margin:14px 0 4px;font-size:14px;font-weight:700;">{_html(heading)}</p>')
        text_parts.append(heading)
        if tier == 3:  # one compact line
            items = [f'{_key_date_label(row["date"], None, language)} {title_of(row)}' for row in tier_rows]
            html_parts.append(f'<p style="margin:0 0 6px;color:#5f6368;font-size:13px;line-height:1.6;">{_html(" · ".join(items))}</p>')
            text_parts.extend([" · ".join(items), ""])
            continue
        for row in tier_rows:
            when = _key_date_label(row["date"], row.get("time"), language)
            status = "" if row.get("status") != "tentative" else (
                f'（{labels["tentative"]}）' if language == "zh-CN" else f' ({labels["tentative"]})')
            html_parts.append('<div style="margin:0;padding:8px 0;font-size:14px;line-height:1.6;">'
                              f'<p style="margin:0;"><strong>{_html(when)}</strong> — {_html(title_of(row))}{_html(status)}</p>')
            text_parts.append(f"- {when} — {title_of(row)}{status}")
            why = _text(row.get(f"why_{suffix}"))
            if why and tier == 1:
                html_parts.append(f'<p style="margin:2px 0;color:#4b5563;font-size:13px;">{_html(labels["why"])}: {_html(why)}</p>')
                text_parts.append(f'  {labels["why"]}: {why}')
            this_month = _text(row.get(f"note_{suffix}"))
            if this_month:
                html_parts.append(f'<p style="margin:2px 0;font-size:13px;">{_html(labels["this_month"])}: {_html(this_month)}</p>')
                text_parts.append(f'  {labels["this_month"]}: {this_month}')
            quote = row.get("quote") if isinstance(row.get("quote"), dict) else None
            rungs = [(_text(rung.get("label")), format_probability(rung.get("probability")))
                     for rung in _records(quote.get("rungs"))] if quote else []
            if language == "zh-CN":
                rungs = [(re.sub(r"^Above ", "高于 ", label), value) for label, value in rungs]
            rungs = [(label, value) for label, value in rungs if label and value != "—"]
            quote_url = _safe_url(quote.get("url")) if quote else ""
            if rungs and quote_url:
                series = _text(quote.get(f"label_{suffix}")) or _text(quote.get("label_en"))
                quote_text = f'Kalshi · {series}: ' + " · ".join(f"{label} {value}" for label, value in rungs)
                html_parts.append(f'<p style="margin:2px 0;font-size:13px;"><a href="{escape(quote_url, quote=True)}" '
                                  f'target="_blank" rel="noopener noreferrer" style="{link_style}">Kalshi</a> · '
                                  f'{_html(series)}: {_html(" · ".join(f"{label} {value}" for label, value in rungs))}</p>')
                text_parts.append(f"  {quote_text}")
            url = _safe_url(row.get("source_url"))
            source = _text(row.get("source_name"))
            if url and source:
                html_parts.append(f'<p style="margin:2px 0 0;color:#5f6368;font-size:12px;">'
                                  f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
                                  f'style="{link_style}">{_html(source)}</a></p>')
                text_parts.append(f"  {source} — {url}")
            html_parts.append('</div>')
        text_parts.append("")
    html_parts.append(f'<p style="margin:10px 0 6px;color:#5f6368;font-size:11px;line-height:1.55;">{_html(labels["note"])}</p></td></tr>')
    text_parts.extend([labels["note"], ""])
    return html_parts, text_parts


_PICK_LABELS = {
    "en": {"heading": "EDITOR'S PICKS", "note": "Editor's note", "headline_only": "Headline only; open the original source for details.",
           "footer": "Titles and summaries are quoted from each page as published; notes are Lévy Quant editorial views."},
    "zh-CN": {"heading": "编辑推荐", "note": "编辑推荐语", "headline_only": "仅含标题；请打开原始来源了解详情。",
              "footer": "标题和摘要照录自原网页（中文版为翻译）；推荐语为 Lévy Quant 编辑观点。"},
}


def _render_editor_picks(value: object, language: str) -> tuple[list[str], list[str]]:
    """Operator-chosen links with the page's own text; no model-written content."""
    rows = [row for row in _records(value) if _text(row.get("title")) and _safe_url(row.get("url"))]
    if not rows:
        return [], []
    labels = _PICK_LABELS[language]
    suffix = "zh" if language == "zh-CN" else "en"
    html_parts = ['<tr data-digest-block="editor-picks"><td style="padding:25px 0 8px;border-bottom:1px solid #dadce0;">'
                  '<h2 style="margin:0;font-size:16px;line-height:1.4;font-weight:700;letter-spacing:0.25px;">'
                  f'{_html(labels["heading"])}</h2></td></tr><tr><td style="padding:4px 0 0;">']
    text_parts = [labels["heading"], "-" * 36]
    for row in rows:
        url = _safe_url(row["url"])
        title = _text(row.get("title"))
        html_parts.append('<div style="margin:0;padding:11px 0;font-size:14px;line-height:1.6;">'
                          f'<p style="margin:0 0 3px;font-weight:bold;"><a href="{escape(url, quote=True)}" target="_blank" '
                          f'rel="noopener noreferrer" style="color:#202124;text-decoration:underline;">{_html(title)}</a></p>')
        text_parts.append(f"- {title}")
        description = _text(row.get("description"))
        body = description if row.get("scope") == "page_meta" and description else (
            labels["headline_only"] if row.get("scope") == "editor_title" else "")
        if body:
            html_parts.append(f'<p style="margin:0 0 4px;">{_html(body)}</p>')
            text_parts.append(body)
        note = _text(row.get(f"note_{suffix}"))
        if note:
            html_parts.append('<p style="margin:5px 0;padding-left:8px;border-left:2px solid #b07a12;color:#4b5563;">'
                              f'<strong>{_html(labels["note"])}:</strong> {_html(note)}</p>')
            text_parts.append(f'{labels["note"]}: {note}')
        site = _text(row.get("site_name")) or urlsplit(url).hostname or ""
        html_parts.append(f'<p style="margin:5px 0 0;color:#5f6368;font-size:12px;line-height:1.6;">'
                          f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
                          f'style="color:#1a73e8;text-decoration:underline;">{_html(site)}</a></p></div>')
        text_parts.extend([f'{site} — {url}', ""])
    html_parts.append(f'<p style="margin:6px 0 6px;color:#5f6368;font-size:11px;line-height:1.55;">{_html(labels["footer"])}</p></td></tr>')
    text_parts.extend([labels["footer"], ""])
    return html_parts, text_parts


def _render_announcements(value: object, language: str) -> tuple[list[str], list[str]]:
    """Operator-written one-off notices (validated upstream); no model text."""
    rows = _records(value)
    if not rows:
        return [], []
    labels = _ANNOUNCEMENT_LABELS[language]
    suffix = "zh" if language == "zh-CN" else "en"
    html_parts = ['<tr data-digest-block="announcement"><td style="padding:14px 16px;background-color:#f1f5fb;'
                  'border-left:3px solid #1a3d7c;">'
                  f'<p style="margin:0 0 6px;font-size:12px;font-weight:700;letter-spacing:0.5px;color:#1a3d7c;">'
                  f'{_html(labels["heading"])}</p>']
    text_parts = [labels["heading"], "-" * 36]
    for row in rows:
        title, body = _text(row.get(f"title_{suffix}")), _text(row.get(f"body_{suffix}"))
        if not title:
            continue
        html_parts.append(f'<p style="margin:0 0 4px;font-size:15px;font-weight:bold;">{_html(title)}</p>'
                          f'<p style="margin:0 0 6px;font-size:14px;line-height:1.6;">{_html(body)}</p>')
        text_parts.extend([title, body])
        links = [(_text(link.get(f"label_{suffix}")), _safe_url(link.get("url"))) for link in _records(row.get("links"))]
        links = [(label, url) for label, url in links if label and url]
        if links:
            html_parts.append('<p style="margin:0 0 4px;font-size:13px;">' + " · ".join(
                f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
                f'style="color:#1a73e8;text-decoration:underline;">{_html(label)}</a>' for label, url in links) + '</p>')
            text_parts.extend(f"{label}: {url}" for label, url in links)
        if row.get("scheduled") is True:
            note = labels["scheduled"].format(date=_meeting_label(row.get("show_on"), language))
            html_parts.append(f'<p style="margin:4px 0 0;color:#7a4f01;font-size:12px;">{_html(note)}</p>')
            text_parts.append(f"!! {note}")
    html_parts.append('</td></tr>')
    text_parts.append("")
    return html_parts, text_parts


def _render_coverage_research(snapshot: object, language: str) -> tuple[list[str], list[str]]:
    """Render the deterministic Research column wrapped in removable markers."""
    from .coverage_research import HTML_END, HTML_START, TEXT_END, TEXT_START
    if not isinstance(snapshot, dict):
        return [], []
    labels = _COVERAGE_LABELS[language]
    preview = snapshot.get("preview") is True
    small = 'margin:4px 0;color:#5f6368;font-size:12px;line-height:1.6;'
    sub = 'margin:14px 0 4px;font-size:14px;font-weight:bold;'
    row = 'margin:0;padding:5px 0;font-size:13px;line-height:1.55;'
    link_style = 'color:#1a73e8;text-decoration:underline;'
    heading = labels["heading"] if preview else labels["heading"].split(" · ")[0]

    def link(name, url):
        safe = _safe_url(url)
        if not safe:
            return _html(name)
        return (f'<a href="{escape(safe, quote=True)}" target="_blank" rel="noopener noreferrer" '
                f'style="{link_style}">{_html(name)}</a>')

    html_parts = [HTML_START,
                  '<tr data-digest-block="coverage-research"><td style="padding:25px 0 8px;border-bottom:1px solid #dadce0;">'
                  '<h2 style="margin:0;font-size:16px;line-height:1.4;font-weight:700;'
                  f'letter-spacing:0.25px;">{_html(heading)}</h2></td></tr><tr><td style="padding:4px 0 0;">']
    text_parts = ([TEXT_START] if preview else []) + [heading, "-" * 36]
    if preview:
        html_parts.append('<p style="margin:8px 0;padding:6px 10px;background-color:#fef7e0;border-left:3px solid #f9ab00;'
                          f'color:#7a4f01;font-size:12px;line-height:1.5;">{_html(labels["preview"])}</p>')
        text_parts.append(f"!! {labels['preview']}")
    # New research (Alpha Lab, Equity Research): each entry links to a GitHub document.
    research = snapshot.get("research") if isinstance(snapshot.get("research"), dict) else {}
    html_parts.append(f'<p style="{sub}">{_html(labels["research"])}</p>')
    text_parts.extend(["", labels["research"]])
    entries = _records(research.get("items"))
    if not entries:
        line = labels["no_research"].format(days=_text(snapshot.get("research_lookback_days")) or "7")
        html_parts.append(f'<p style="{small}">{_html(line)}</p>')
        text_parts.append(line)
    suffix = "zh" if language == "zh-CN" else "en"
    for entry in entries:
        preferred = entry.get("link_en") if language == "en" else None
        url = _safe_url(preferred or entry.get("link") or entry.get("url"))
        read_label = labels["read_on_github"] if url.startswith("https://github.com/") else labels["read_full"]
        title, summary = _text(entry.get(f"title_{suffix}")), _text(entry.get(f"summary_{suffix}"))
        if not url or not title:
            continue
        status = labels["statuses"].get(entry.get("status"), "")
        meta = " · ".join(part for part in (_text(entry.get("project")), _meeting_label(entry.get("date"), language),
                                            status) if part)
        html_parts.append('<div style="margin:0;padding:8px 0;font-size:14px;line-height:1.6;">'
                          f'<p style="margin:0 0 3px;font-weight:bold;">{link(title, url)}</p>'
                          f'<p style="margin:0 0 4px;">{_html(summary)}</p>'
                          f'<p style="{small}">{_html(meta)} · {link(read_label, url)}</p></div>')
        colon = "：" if language == "zh-CN" else ": "
        text_parts.extend([f"- {title}", summary, f"{meta} · {read_label}{colon}{url}"])
    catalogs = [(_text(c.get("name")), _safe_url(c.get("url"))) for c in _records(research.get("catalogs"))]
    catalogs = [(name, url) for name, url in catalogs if name and url]
    if catalogs:
        html_parts.append(f'<p style="{small}">{_html(labels["catalogs"])}'
                          + " · ".join(link(name, url) for name, url in catalogs) + '</p>')
        text_parts.append(labels["catalogs"] + " · ".join(f"{name} — {url}" for name, url in catalogs))
    count = research.get("rejected")
    if type(count) is int and count > 0:
        html_parts.append(f'<p style="{small}">{_html(labels["rejected"].format(count=count))}</p>')
        text_parts.append(labels["rejected"].format(count=count))
    if entries:
        html_parts.append(f'<p style="{small}"><em>{_html(labels["note_research"])}</em></p>')
        text_parts.append(labels["note_research"])

    tickers = ", ".join(_text(t) for t in snapshot.get("tickers", []) if isinstance(t, str))
    if tickers:
        line = labels["tickers"].format(tickers=tickers)
        html_parts.append(f'<p style="{sub}">{_html(labels["calendar"])}</p><p style="{small}">{_html(line)}</p>')
        text_parts.extend(["", labels["calendar"], line])
    else:
        html_parts.append(f'<p style="{sub}">{_html(labels["calendar"])}</p>')
        text_parts.extend(["", labels["calendar"]])

    # Calendar
    events = _records(snapshot.get("calendar"))
    if not events:
        html_parts.append(f'<p style="{small}">{_html(labels["no_calendar"])}</p>')
        text_parts.append(labels["no_calendar"])
    for kind, heading in (("upcoming", labels["upcoming"]), ("filed", labels["filed"].format(days=_text(snapshot.get("filing_lookback_days")) or "14"))):
        group = [event for event in events if event.get("kind") == kind]
        if not group:
            continue
        html_parts.append(f'<p style="{small}font-weight:bold;">{_html(heading)}</p>')
        text_parts.append(f"{heading}:")
        for event in group:
            day = _meeting_label(event.get("date"), language)
            label = _text(event.get("label_zh" if language == "zh-CN" else "label_en"))
            if not day or not label:
                continue
            ticker, source = _text(event.get("ticker")), _text(event.get("source"))
            html_parts.append(f'<p style="{row}"><strong>{_html(day)} · {_html(ticker)}</strong> — {_html(label)}'
                              f'<br><span style="color:#5f6368;font-size:12px;">{link(source, event.get("url"))}</span></p>')
            url = _safe_url(event.get("url"))
            text_parts.append(f"- {day} · {ticker} — {label} ({source}{' — ' + url if url else ''})")

    # Industry headlines
    html_parts.append(f'<p style="{sub}">{_html(labels["industry"])}</p>')
    text_parts.extend(["", labels["industry"]])
    items = _records(snapshot.get("industry"))
    if not items:
        html_parts.append(f'<p style="{small}">{_html(labels["no_industry"])}</p>')
        text_parts.append(labels["no_industry"])
    for item in items:
        title, source = _text(item.get("title")), _text(item.get("source"))
        when = format_new_york_time(item.get("published_at"))
        tags = " ".join(f"[{_text(tag)}]" for tag in item.get("tickers", []) if isinstance(tag, str))
        prefix = tags + " " if tags else ""
        html_parts.append(f'<p style="{row}">{_html(prefix)}{link(title, item.get("url"))}'
                          f'<br><span style="color:#5f6368;font-size:12px;">{_html(source)} · {_html(when)}</span></p>')
        url = _safe_url(item.get("url"))
        text_parts.append(f"- {prefix}{title} ({source} · {when}){' — ' + url if url else ''}")

    gaps = [_text(name) for name in snapshot.get("gaps", []) if isinstance(name, str) and _text(name)]
    note = labels["note"].format(time=format_new_york_time(snapshot.get("as_of")))
    if gaps:
        line = labels["gaps"].format(names=", ".join(gaps))
        html_parts.append(f'<p style="{small}">{_html(line)}</p>')
        text_parts.extend(["", line])
    html_parts.append(f'<p style="margin:10px 0 6px;color:#5f6368;font-size:12px;line-height:1.6;">{_html(note)}</p></td></tr>')
    html_parts.append(HTML_END)
    text_parts.extend([note, *([TEXT_END] if preview else []), ""])
    return html_parts, text_parts


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def format_new_york_time(value: object) -> str:
    """Display a known instant in New York; preserve dates without a known offset."""
    text = _text(value)
    if not text or text.endswith(("-00:00", "-0000")):
        return text
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        instant = datetime.fromisoformat(normalized)
        if instant.utcoffset() is None:
            return text
        local = instant.astimezone(ZoneInfo("America/New_York"))
    except (ValueError, OverflowError):
        return text
    return local.strftime("%Y-%m-%d %H:%M %Z")


def _html(value: object) -> str:
    return escape(_text(value), quote=True).replace("\n", "<br>")


def _safe_url(value: object) -> str:
    """Return an absolute HTTP(S) URL, or no URL for malformed input."""
    if not isinstance(value, str):
        return ""
    candidate = value.strip()
    if not candidate or any(
        char.isspace() or ord(char) < 32 or ord(char) == 127
        or char in '\\<>"\''
        for char in candidate
    ):
        return ""
    try:
        parsed = urlsplit(candidate)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.netloc
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return ""
        # Accessing port validates malformed/non-numeric/out-of-range ports.
        parsed.port
    except ValueError:
        return ""
    return candidate


def _records(value: object) -> list[dict]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _item_sources(item: dict, article_index: dict[str, dict]) -> list[tuple[str, dict]]:
    identifiers = item.get("source_ids", [])
    if not isinstance(identifiers, list):
        return []
    seen = set()
    selected = []
    for identifier in identifiers:
        if not isinstance(identifier, str) or identifier in seen:
            continue
        seen.add(identifier)
        if identifier in article_index:
            selected.append((identifier, article_index[identifier]))
    return selected


def _digest_language(digest: dict) -> str:
    return "zh-CN" if _text(digest.get("language", "zh-CN")).lower().startswith("zh") else "en"


def _document_start(title: str, language: str) -> str:
    return "".join([
        '<!doctype html>',
        f'<html lang="{language}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>{escape(title, quote=True)}</title></head>',
        '<body style="margin:0;padding:0;background-color:#ffffff;color:#202124;',
        'font-family:Arial,Helvetica,sans-serif;">',
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" ',
        'style="width:100%;border-collapse:collapse;background-color:#ffffff;">',
        '<tr><td align="center" style="padding:22px 16px;">',
        '<table role="presentation" width="760" cellpadding="0" cellspacing="0" border="0" ',
        'style="width:100%;max-width:760px;border-collapse:collapse;text-align:left;">',
    ])


def _render_digest_body(digest: dict, articles: list[dict]) -> tuple[list[str], list[str], set[str]]:
    """Render trusted markup from escaped fields, excluding document and footer."""
    language = _digest_language(digest)
    labels = _LABELS[language]
    title = _text(digest.get("title")) or "Lévy Quant Daily"
    edition = _text(digest.get("edition"))
    date = _text(digest.get("date"))
    cutoff = format_new_york_time(digest.get("cutoff")) or labels["not_provided"]
    subtitle = " · ".join(part for part in (edition, date) if part)
    mode = _text(digest.get("mode")).lower()
    banner = labels["demo"] if mode == "demo" else labels["unknown_mode"] if mode != "live" else ""

    article_index: dict[str, dict] = {}
    for article in _records(articles):
        identifier = article.get("id")
        if isinstance(identifier, str) and identifier and identifier not in article_index:
            article_index[identifier] = article

    html_parts = []
    text_parts = []
    if banner:
        html_parts.append(
            '<tr><td style="padding:12px 14px;background-color:#fce8e6;'
            'border:2px solid #b3261e;color:#8c1d18;font-size:15px;line-height:1.5;'
            f'font-weight:bold;">{_html(banner)}</td></tr>'
        )
        text_parts.extend([f"!!! {banner} !!!", ""])

    html_parts.append(
        '<tr><td style="padding:16px 0 18px;">'
        f'<h1 style="margin:0 0 8px;font-size:27px;line-height:1.25;font-weight:700;">{_html(title)}</h1>'
    )
    if subtitle:
        html_parts.append(f'<p style="margin:0 0 6px;font-size:15px;line-height:1.5;">{_html(subtitle)}</p>')
    html_parts.append(
        '<p style="margin:0;color:#5f6368;font-size:12px;line-height:1.5;">'
        f'{_html(labels["cutoff"])}: {_html(cutoff)}</p></td></tr>'
    )
    text_parts.append(title)
    if subtitle:
        text_parts.append(subtitle)
    text_parts.extend([f'{labels["cutoff"]}: {cutoff}', ""])
    key_block = digest.get("key_dates") if isinstance(digest.get("key_dates"), dict) else None
    if key_block and key_block.get("mode") == "next":  # one line right under the masthead
        line_html, line_text = _render_key_dates(key_block, language)
        html_parts.extend(line_html)
        text_parts.extend(line_text)
    notice_html, notice_text = _render_announcements(digest.get("announcements"), language)
    html_parts.extend(notice_html)
    text_parts.extend(notice_text)
    odds_html, odds_text = _render_fed_odds(digest.get("prediction_markets"), language)
    html_parts.extend(odds_html)
    text_parts.extend(odds_text)
    if key_block and key_block.get("mode") == "full":  # month view after the Fed odds
        dates_html, dates_text = _render_key_dates(key_block, language)
        html_parts.extend(dates_html)
        text_parts.extend(dates_text)
    picks_html, picks_text = _render_editor_picks(digest.get("editor_picks"), language)
    html_parts.extend(picks_html)
    text_parts.extend(picks_text)
    coverage_html, coverage_text = _render_coverage_research(digest.get("coverage_research"), language)
    html_parts.extend(coverage_html)
    text_parts.extend(coverage_text)

    linked_ids = set()
    item_count = 0
    for section in _records(digest.get("sections", [])):
        items = _records(section.get("items", []))
        if not items:
            continue
        section_title = _text(section.get("title")) or _text(section.get("id"))
        html_parts.append(
            '<tr><td style="padding:25px 0 8px;border-bottom:1px solid #dadce0;">'
            '<h2 style="margin:0;font-size:16px;line-height:1.4;font-weight:700;'
            f'letter-spacing:0.25px;">{_html(section_title)}</h2></td></tr>'
            '<tr><td style="padding:4px 0 0;">'
        )
        text_parts.extend([section_title, "-" * 36])
        for item in items:
            item_count += 1
            item_title = _text(item.get("title"))
            summary = _text(item.get("summary"))
            analysis = _text(item.get("analysis"))
            html_parts.append('<div style="margin:0;padding:11px 0;font-size:14px;line-height:1.6;">')
            if item_title:
                html_parts.append(f'<p style="margin:0 0 3px;font-weight:bold;">{_html(item_title)}</p>')
                text_parts.append(f"- {item_title}")
            if summary:
                html_parts.append(f'<p style="margin:0 0 4px;">{_html(summary)}</p>')
                text_parts.append(summary)
            if analysis:
                html_parts.append(
                    '<p style="margin:5px 0;color:#4b5563;">'
                    f'<strong>{_html(labels["analysis"])}:</strong> {_html(analysis)}</p>'
                )
                text_parts.append(f'{labels["analysis"]}: {analysis}')

            sources_html = []
            sources_text = []
            has_link = False
            for identifier, article in _item_sources(item, article_index):
                source_name = _text(article.get("source")) or _text(article.get("title")) or labels["source"]
                published_at = format_new_york_time(article.get("published_at"))
                safe_url = _safe_url(article.get("url"))
                timestamp = f" · {published_at}" if published_at else ""
                if safe_url:
                    linked_ids.add(identifier)
                    has_link = True
                    sources_html.append(
                        f'<a href="{escape(safe_url, quote=True)}" '
                        'target="_blank" rel="noopener noreferrer" '
                        f'style="color:#1a73e8;text-decoration:underline;">{_html(source_name)}</a>{_html(timestamp)}'
                    )
                    sources_text.append(f"{source_name}{timestamp} — {safe_url}")
                else:
                    sources_html.append(f'{_html(source_name)}{_html(timestamp)} ({_html(labels["unavailable_link"])})')
                    sources_text.append(f'{source_name}{timestamp} ({labels["unavailable_link"]})')
            if not has_link:
                sources_html.append(_html(labels["missing_source"]))
                sources_text.append(labels["missing_source"])
            html_parts.append(
                '<p style="margin:5px 0 0;color:#5f6368;font-size:12px;line-height:1.6;">'
                + '<br>'.join(sources_html) + '</p></div>'
            )
            text_parts.extend(f'{labels["source"]}: {source}' for source in sources_text)
            text_parts.append("")
        html_parts.append('</td></tr>')

    if not item_count:
        html_parts.append(f'<tr><td style="padding:20px 0;font-size:14px;">{_html(labels["empty"])}</td></tr>')
        text_parts.extend([labels["empty"], ""])
    warnings = digest.get("coverage_warnings", [])
    if not isinstance(warnings, list):
        warnings = [warnings] if warnings else []
    warnings = [_text(warning) for warning in warnings if _text(warning)]
    if warnings:
        html_parts.append(
            '<tr data-digest-block="coverage"><td style="padding:16px 0 12px;'
            'border-top:1px solid #e5e7eb;color:#6b7280;font-size:11px;line-height:1.55;">'
            f'<strong style="font-size:11px;font-weight:600;">{_html(labels["coverage"])}</strong>'
        )
        text_parts.append(labels["coverage"])
        for warning in warnings:
            html_parts.append(f'<div style="margin-top:4px;">{_html(warning)}</div>')
            text_parts.append(f"- {warning}")
        html_parts.append('</td></tr>')
        text_parts.append("")
    return html_parts, text_parts, linked_ids


def _render_document(body: str, text_parts: list[str], *, title: str, language: str,
                     linked_ids: set[str], personalize: bool) -> tuple[str, str]:
    labels = _LABELS[language]
    footer = f'Lévy Quant · Macro, U.S. equities and quantitative research · {labels["source_count"]}: {len(linked_ids)}'
    recipient_slot = RECIPIENT_FOOTER_SLOT if personalize else ""
    footer_html = (
        '<tr data-digest-block="footer"><td style="padding:16px 0 0;border-top:1px solid #dadce0;'
        f'color:#70757a;font-size:12px;line-height:1.5;">{_html(footer)}{recipient_slot}</td></tr>'
        '</table></td></tr></table></body></html>'
    )
    return (_document_start(title, language) + body + footer_html,
            "\n".join([*text_parts, footer]).rstrip() + "\n")


def render_digest(digest: dict, articles: list[dict]) -> tuple[str, str]:
    """Return complete HTML and plain text without sending or writing files."""
    html_parts, text_parts, linked_ids = _render_digest_body(digest, articles)
    return _render_document("".join(html_parts), text_parts,
                            title=_text(digest.get("title")) or "Lévy Quant Daily",
                            language=_digest_language(digest), linked_ids=linked_ids,
                            personalize=digest.get("footer_personalization") is True)


def _bilingual_structure(digest: dict) -> list:
    return [(section.get("id"), [item.get("source_ids", [])
             for item in _records(section.get("items", []))])
            for section in _records(digest.get("sections", []))]


def render_bilingual_digest(english: dict, chinese: dict, articles: list[dict]) -> tuple[str, str]:
    """Render full English then Chinese copies with one common recipient footer.

    Translation/provenance validation belongs upstream. This boundary additionally
    rejects mismatched edition metadata and ordered source-reference structures.
    """
    if (any(_text(english.get(key)) != _text(chinese.get(key)) for key in ("date", "cutoff", "mode"))
            or _bilingual_structure(english) != _bilingual_structure(chinese)):
        raise ValueError("Bilingual digests must share edition metadata and ordered source references.")
    bodies, text_parts, linked_ids = [], [], set()
    for digest, language, heading in ((english, "en", "English edition"),
                                      (chinese, "zh-CN", "简体中文版")):
        rows, lines, cited = _render_digest_body({**digest, "language": language}, articles)
        bodies.append(
            f'<tr><td lang="{language}" data-digest-language="{language}" style="padding:0;">'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            'style="width:100%;border-collapse:collapse;text-align:left;">'
            '<tr><td style="padding:18px 0 0;color:#5f6368;font-size:13px;line-height:1.5;'
            f'font-weight:700;">{heading}</td></tr>'
            + "".join(rows) + '</table></td></tr>'
        )
        text_parts.extend([heading, "", *lines])
        linked_ids.update(cited)
    return _render_document("".join(bodies), text_parts,
                            title=_text(english.get("title")) or "Lévy Quant Daily",
                            language="en", linked_ids=linked_ids,
                            personalize=any(digest.get("footer_personalization") is True
                                            for digest in (english, chinese)))
