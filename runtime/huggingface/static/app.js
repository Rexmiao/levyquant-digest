(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const LANGUAGE_KEY = 'levyquant.uiLanguage';
  const THEME_KEY = 'levyquant.theme';
  function savedTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      if (saved === 'light' || saved === 'dark') return saved;
    } catch { /* Without browser storage the page follows the system setting. */ }
    return null;
  }
  // Apply a remembered Day/Night choice before the rest of the page script runs.
  if (savedTheme()) document.documentElement.setAttribute('data-theme', savedTheme());
  const TEXT = {
    en: {
      msgServiceUnavailable: 'The service is temporarily unavailable. Please try again.',
      msgStaleSession: 'This administrator session has ended.',
      msgInvalidAdmin: 'The administrator credential is incorrect.',
      msgRateLimited: 'Too many requests. Please try again shortly.',
      msgTemporaryUnavailable: 'The service is temporarily unavailable. Please check the dashboard.',
      msgOperationFailed: 'The request could not be completed. Please try again.',
      flowTitleConfirm: 'Confirm your email.',
      flowTitleUnsubscribe: 'Leave the list.',
      flowDescriptionConfirm: 'One last step: confirm that you want to receive the Lévy Quant morning briefing.',
      flowDescriptionUnsubscribe: 'Click below to stop receiving the briefing at this address.',
      flowButtonConfirm: 'Confirm subscription',
      flowButtonUnsubscribe: 'Unsubscribe',
      flowInvalidLink: 'This link is incomplete. Please use the link from your email.',
      flowConfirmed: 'You are subscribed. Your next briefing will arrive in the morning.',
      flowUnsubscribed: 'You have been unsubscribed.',
      flowExpired: 'This link is invalid or has expired. You can request a new confirmation on the home page.',
      flowFailed: 'We could not complete this request. Please try again shortly.',
      publicEditionFallback: 'Morning briefing',
      publicPreviewNotice: 'The published edition, with links to the original sources.',
      publicPreviewPreparing: 'The first public edition is being prepared. The actual briefing will appear here once it is published.',
      publicPreviewEmptyHeading: 'Take a look before you subscribe.',
      comingSoon: 'Coming soon',
      signupOpen: 'Get the morning briefing →',
      signupClosed: 'Subscriptions opening soon',
      signupSubmitting: 'Submitting…',
      signupCheckEmail: 'Check your inbox and Spam/Junk folder for the Lévy Quant confirmation email. Open the email link and select "Confirm subscription" on the page to finish. If you are already subscribed, no action is needed.',
      signupFailed: 'We could not accept this request. Please check your address or try again later.',
      subscriberCount: '{count} confirmed',
      subscriberFiltersLabel: 'Filter subscribers', subscriberSearchLabel: 'Search',
      subscriberSearchPlaceholder: 'Search by email', subscriberFilterLabel: 'Status',
      subscriberFilterAll: 'All statuses ({count})', subscriberFilterOption: '{label} ({count})',
      subscriberShowing: 'Showing {shown} of {total}', subscriberNoMatch: 'No subscribers match this search or status.',
      noSubscriptions: 'No public subscription records yet.',
      unsubscribeAction: 'Unsubscribe',
      runsUnavailable: 'Run history is temporarily unavailable. Please refresh later.',
      noRuns: 'No workflow runs to show yet.',
      runLabel: 'Run #{id}',
      adminMissing: 'Configuration needed: {names}',
      adminConnected: 'Connected. Manage subscriptions, previews and delivery tasks here.',
      adminOriginsInvalid: 'DIGEST_ADMIN_ORIGINS is set but not valid, so admin sign-in works only on the main address. Use exact https origins, lowercase, without a trailing slash or port.',
      subscribersUnavailable: 'Subscriber list temporarily unavailable',
      stateReadFailed: 'Subscription status could not be read. Please try again later.',
      previewReady: 'Your private preview is ready. Review it before publishing.',
      previewFailed: 'Preview generation failed. Please check the news sources and model configuration.',
      previewPending: 'The preview is still running. Please refresh later.',
      validatingAdmin: 'Verifying…',
      previewGenerating: 'Collecting and preparing the briefing. This may take a few minutes…',
      previewPublished: 'Published. Visitors can now read this preview.',
      sendQueued: 'Delivery task submitted. Refresh the run history to check the actual delivery result.',
      statePending: 'Pending confirmation', stateConfirmed: 'Confirmed', stateSeeded: 'Existing list',
      stateSuppressed: 'Stopped by owner', stateUnsubscribed: 'Unsubscribed', stateUnknown: 'Unknown',
      stateQueued: 'Queued', stateInProgress: 'In progress', stateCompleted: 'Completed',
      stateSuccess: 'Succeeded', stateFailure: 'Failed', stateCancelled: 'Cancelled',
      stateSkipped: 'Skipped', stateTimedOut: 'Timed out', stateWaiting: 'Waiting',
      stateRequested: 'Requested', stateActionRequired: 'Action required'
    },
    zh: {
      msgServiceUnavailable: '服务暂时不可用，请稍后再试。',
      msgStaleSession: '当前管理会话已结束。',
      msgInvalidAdmin: '管理员凭据不正确。',
      msgRateLimited: '操作较频繁，请稍后再试。',
      msgTemporaryUnavailable: '服务暂不可用，请查看后台状态。',
      msgOperationFailed: '操作未完成，请稍后重试。',
      flowTitleConfirm: '确认你的邮箱。',
      flowTitleUnsubscribe: '取消订阅。',
      flowDescriptionConfirm: '最后一步：确认你希望收到 Lévy Quant 每日晨间简报。',
      flowDescriptionUnsubscribe: '点击下方按钮，停止向这个邮箱发送简报。',
      flowButtonConfirm: '确认订阅',
      flowButtonUnsubscribe: '取消订阅',
      flowInvalidLink: '链接不完整，请使用邮件中的确认链接。',
      flowConfirmed: '订阅成功，你将在早晨收到下一期简报。',
      flowUnsubscribed: '已取消订阅。',
      flowExpired: '链接无效或已过期，你可以回到首页重新申请确认邮件。',
      flowFailed: '暂时无法完成操作，请稍后再试。',
      publicEditionFallback: '晨间简报',
      publicPreviewNotice: '已发布的本期简报，附原始来源链接。',
      publicPreviewPreparing: '首期公开简报正在准备中，发布后将在这里展示实际内容。',
      publicPreviewEmptyHeading: '先读一篇，再决定订阅。',
      comingSoon: '即将发布',
      signupOpen: '订阅每日晨间简报 →',
      signupClosed: '订阅即将开放',
      signupSubmitting: '正在提交…',
      signupCheckEmail: '请检查收件箱及 Spam/Junk（垃圾邮件）文件夹，找到 Lévy Quant 订阅确认邮件。打开邮件中的链接，并在页面点击“确认订阅”完成确认。已订阅的邮箱无需重复操作。',
      signupFailed: '暂时无法提交，请检查邮箱地址或稍后重试。',
      subscriberCount: '{count} 位已确认',
      subscriberFiltersLabel: '筛选订阅者', subscriberSearchLabel: '搜索',
      subscriberSearchPlaceholder: '按邮箱搜索', subscriberFilterLabel: '状态',
      subscriberFilterAll: '全部状态（{count}）', subscriberFilterOption: '{label}（{count}）',
      subscriberShowing: '显示 {shown} / 共 {total} 位', subscriberNoMatch: '没有符合当前搜索或状态的订阅者。',
      noSubscriptions: '尚无公开订阅记录。',
      unsubscribeAction: '取消订阅',
      runsUnavailable: '运行记录暂时无法读取，请稍后刷新。',
      noRuns: '暂无可显示的运行记录。',
      runLabel: '运行 #{id}',
      adminMissing: '待配置：{names}',
      adminConnected: '后台已连接，可管理订阅、预览和发送任务。',
      adminOriginsInvalid: 'DIGEST_ADMIN_ORIGINS 已设置但格式无效，目前只能在主地址登录后台。请填写精确的 https 地址：全部小写，不带结尾斜杠或端口。',
      subscribersUnavailable: '订阅名单暂时无法读取',
      stateReadFailed: '订阅状态读取失败，请稍后重试。',
      previewReady: '私人预览已生成，审阅后即可发布到公开页面。',
      previewFailed: '预览生成失败，请检查新闻来源和模型配置。',
      previewPending: '预览尚未完成，请稍后刷新。',
      validatingAdmin: '正在验证…',
      previewGenerating: '正在采集和整理简报，可能需要几分钟…',
      previewPublished: '已发布，访客现在可以看到这份预览。',
      sendQueued: '发送任务已提交，请稍后刷新运行记录，核实实际投递结果。',
      statePending: '待确认', stateConfirmed: '已确认', stateSeeded: '原有名单',
      stateSuppressed: '已由管理员停止', stateUnsubscribed: '已退订', stateUnknown: '未知',
      stateQueued: '排队中', stateInProgress: '运行中', stateCompleted: '已完成',
      stateSuccess: '成功', stateFailure: '失败', stateCancelled: '已取消',
      stateSkipped: '已跳过', stateTimedOut: '超时', stateWaiting: '等待中',
      stateRequested: '已申请', stateActionRequired: '需要操作'
    }
  };
  Object.assign(TEXT.en, {
  "publicDescription": "A daily briefing on macro, U.S. equities and quantitative research.",
  "publicPageTitle": "Lévy Quant — The morning briefing",
  "brandHomeLabel": "Lévy Quant home",
  "homeSubscribeLink": "Home & Subscribe",
  "languageSwitcher": "Interface language",
  "switchToChinese": "Switch to Chinese",
  "languageToggle": "Chinese interface",
  "switchToEnglish": "Switch to English",
  "themeSwitcher": "Color theme",
  "themeDay": "Day",
  "themeNight": "Night",
  "heroEyebrow": "THE MORNING BRIEFING",
  "heroTitleLine1": "Macro. Markets.",
  "heroTitleLine2": "Research that matters.",
  "heroCopy": "Macro, U.S. equities and quantitative research, brought together in one considered daily read.",
  "heroFrequency": "Every morning",
  "heroSchedule": "Around 7 AM · New York",
  "heroPrice": "Free to read",
  "latestEditionEyebrow": "THE LATEST EDITION",
  "contentLanguageNotice": "Edition language: English.",
  "contentBilingualNotice": "English edition followed by Simplified Chinese.",
  "previewPaperLabel": "LÉVY QUANT / MORNING EDITION",
  "previewMacro": "Macro & policy",
  "previewEquities": "U.S. companies & sectors",
  "previewResearch": "Quantitative research",
  "publicPreviewTitle": "Latest Lévy Quant briefing",
  "signupEyebrow": "A BETTER MORNING ROUTINE",
  "signupTitleLine1": "Stay informed.",
  "signupTitleLine2": "Keep your inbox useful.",
  "signupCopy": "Read the preview, then decide. We send one daily briefing, with links to the original sources.",
  "emailLabel": "Your email address",
  "emailPlaceholder": "you@example.com",
  "websiteLabel": "Website",
  "signupConfirmationNote": "By subscribing, you agree to receive the morning briefing by email. Confirm your email to join; you can unsubscribe at any time from any issue.",
  "privacyTitle": "How your email is used",
  "privacyCopy": "We use your address to send the briefing and subscription confirmation messages. Your address and the subscriber list are not displayed publicly. You can leave using the link in any issue.",
  "insideBriefingLabel": "Inside the briefing",
  "insideMacroTitle": "Macro & markets",
  "insideMacroCopy": "Policy and economic developments that matter for the trading day.",
  "insideEquitiesTitle": "U.S. equities",
  "insideEquitiesCopy": "Company disclosures, sector developments and the events worth following.",
  "insideResearchTitle": "Quant research",
  "insideResearchCopy": "New papers and methods, with a clear path back to the original research.",
  "subscriptionEyebrow": "YOUR SUBSCRIPTION",
  "backToBriefing": "Back to the briefing",
  "footerHabit": "A daily reading habit.",
  "footerContext": "Public sources. Original links. Clear context.",
  "footerAdminLogin": "Admin",
  "adminPageTitle": "Lévy Quant — Private console",
  "adminNavLabel": "Private console",
  "adminLoginEyebrow": "OWNER ACCESS",
  "adminLoginTitle": "Manage your briefing.",
  "adminLoginCopy": "Enter the SPACE_ADMIN_TOKEN configured in Hugging Face Secrets. Your credential stays in this page's memory only.",
  "adminTokenLabel": "Administrator access token",
  "adminTokenPlaceholder": "Your administrator token",
  "adminLoginButton": "Open private console",
  "adminDashboardEyebrow": "THE CONTROL ROOM",
  "adminDashboardTitle": "Daily briefing",
  "adminSchedule": "Starts at 6:45 AM New York time so the briefing arrives around 7 AM. Fixed internal recipients stay on a separate list.",
  "adminLogout": "Sign out",
  "adminGenerate": "Generate private preview",
  "adminPublish": "Publish to public page",
  "adminSend": "Send this edition",
  "adminRefresh": "Refresh status",
  "adminSubscribersEyebrow": "SUBSCRIBERS",
  "adminSubscribersTitle": "Subscriber list",
  "adminSubscribersCopy": "Public signups confirm by email. Administrators may confirm a recipient only with their prior consent. Fixed internal recipients remain on a separate protected list.",
  "adminEmailColumn": "Email",
  "adminStatusColumn": "Status",
  "adminActionColumn": "Manage",
  "adminActivityEyebrow": "DELIVERY ACTIVITY",
  "adminActivityTitle": "Delivery runs",
  "adminActivityCopy": "A queued or successful run does not prove inbox arrival. Check delivery results and actual receipt.",
  "adminDraftEyebrow": "PRIVATE DRAFT",
  "adminDraftTitle": "Preview awaiting publication",
  "adminDraftCopy": "Visitors can see this draft only after you choose Publish to public page.",
  "privatePreviewTitle": "Private Lévy Quant preview",
  "adminPublicLink": "Open the public briefing"
});
  Object.assign(TEXT.zh, {
  "publicDescription": "每日汇总宏观、美股与量化研究的重点动态。",
  "publicPageTitle": "Lévy Quant｜宏观、美股与量化研究",
  "brandHomeLabel": "Lévy Quant 首页",
  "homeSubscribeLink": "首页与订阅",
  "languageSwitcher": "界面语言",
  "switchToChinese": "切换到中文",
  "languageToggle": "中文界面",
  "switchToEnglish": "切换到英文",
  "themeSwitcher": "页面配色",
  "themeDay": "日间",
  "themeNight": "夜间",
  "heroEyebrow": "每日晨间简报",
  "heroTitleLine1": "宏观、美股与量化研究，",
  "heroTitleLine2": "每日精读。",
  "heroCopy": "每日精选宏观、美股与量化研究动态，附原始来源链接，帮助你了解重要进展。",
  "heroFrequency": "每日晨间",
  "heroSchedule": "纽约时间约早上 7 点",
  "heroPrice": "免费阅读",
  "latestEditionEyebrow": "最新一期",
  "contentLanguageNotice": "本期正文：英文。",
  "contentBilingualNotice": "本期正文先英文，后简体中文。",
  "previewPaperLabel": "LÉVY QUANT / 晨间简报",
  "previewMacro": "宏观与政策",
  "previewEquities": "美股公司与行业",
  "previewResearch": "量化研究",
  "publicPreviewTitle": "最新 Lévy Quant 简报",
  "signupEyebrow": "让早晨更有收获",
  "signupTitleLine1": "掌握重要动态。",
  "signupTitleLine2": "让每封邮件都有价值。",
  "signupCopy": "先阅读预览，再决定是否订阅。每天一份简报，附原始来源链接。",
  "emailLabel": "你的邮箱地址",
  "emailPlaceholder": "you@example.com",
  "websiteLabel": "网站",
  "signupConfirmationNote": "订阅即表示你同意通过邮件接收每日晨间简报。确认邮箱后完成订阅，可随时通过任一期简报中的链接退订。",
  "privacyTitle": "我们如何使用你的邮箱",
  "privacyCopy": "你的邮箱仅用于发送简报及订阅确认邮件，邮箱和订阅名单不会公开。可通过任一期简报中的链接退订。",
  "insideBriefingLabel": "简报内容",
  "insideMacroTitle": "宏观与市场",
  "insideMacroCopy": "关注政策、经济数据与影响交易日的重要变化。",
  "insideEquitiesTitle": "美股动态",
  "insideEquitiesCopy": "公司公告、行业进展与值得跟进的市场事件。",
  "insideResearchTitle": "量化研究",
  "insideResearchCopy": "精选新论文与研究方法，附原始研究链接。",
  "subscriptionEyebrow": "订阅管理",
  "backToBriefing": "返回简报首页",
  "footerHabit": "每天，读懂重要动态。",
  "footerContext": "公开来源 · 原文链接 · 清晰背景",
  "footerAdminLogin": "管理员登录",
  "adminPageTitle": "Lévy Quant｜私人管理后台",
  "adminNavLabel": "私人管理后台",
  "adminLoginEyebrow": "管理员入口",
  "adminLoginTitle": "管理你的简报。",
  "adminLoginCopy": "输入你在 Hugging Face Secrets 中设置的 SPACE_ADMIN_TOKEN。凭据仅保留在当前页面内存中。",
  "adminTokenLabel": "管理员访问凭据",
  "adminTokenPlaceholder": "输入管理员访问凭据",
  "adminLoginButton": "进入管理后台",
  "adminDashboardEyebrow": "管理控制台",
  "adminDashboardTitle": "日报管理",
  "adminSchedule": "每天纽约时间 06:45 启动，读者约在早上 7 点收到。固定内部收件人名单单独保留。",
  "adminLogout": "退出登录",
  "adminGenerate": "生成私人预览",
  "adminPublish": "发布到公开页面",
  "adminSend": "发送本期日报",
  "adminRefresh": "刷新状态",
  "adminSubscribersEyebrow": "订阅读者",
  "adminSubscribersTitle": "订阅名单",
  "adminSubscribersCopy": "公开订阅需通过邮件确认。管理员仅可在对方事先同意后将其设为已确认。固定内部收件人由独立名单保护。",
  "adminEmailColumn": "邮箱",
  "adminStatusColumn": "状态",
  "adminActionColumn": "管理",
  "adminActivityEyebrow": "投递记录",
  "adminActivityTitle": "发送任务",
  "adminActivityCopy": "任务已排队或执行成功，并不等于邮件已进入收件箱。请结合投递结果与实际收件核实。",
  "adminDraftEyebrow": "私人草稿",
  "adminDraftTitle": "待发布预览",
  "adminDraftCopy": "点击“发布到公开页面”后，访客才能看到这份草稿。",
  "privatePreviewTitle": "私人日报预览",
  "adminPublicLink": "打开公开订阅页"
});
  Object.assign(TEXT.en, {
    moomooSourcesEyebrow: 'NEWS SOURCES',
    moomooSettingsTitle: 'Moomoo search keywords',
    moomooSettingsCopy: "Choose the companies or topics to look for in Moomoo's public news search.",
    moomooApplyNotice: 'Saved keywords apply to the next website preview and new daily editions. Editions already sent stay unchanged. Saving does not send email.',
    moomooQueriesLabel: 'Search keywords',
    moomooQueriesHelp: 'One keyword or phrase per line. Use 1–8 lines, up to 200 characters each.',
    moomooQueriesPlaceholder: 'Federal Reserve\nApple\nNVIDIA',
    moomooSave: 'Save keywords',
    moomooReload: 'Reload saved keywords',
    moomooReloadNotice: 'Reloading replaces unsaved edits with the saved keywords.',
    moomooLoading: 'Loading saved keywords…',
    moomooLoaded: 'Saved keywords loaded.',
    moomooDirty: 'Unsaved changes.',
    moomooSaving: 'Saving keywords…',
    moomooSaved: 'Keywords saved. They will be used for the next preview and new editions.',
    moomooConflict: 'Another session changed these keywords. Refresh status to keep this draft and load the latest version, or reload saved keywords to replace it.',
    moomooUnavailable: 'Keywords could not be loaded or the save could not be verified. Your draft is kept. Reload saved keywords or refresh status before saving.',
    moomooInvalid: 'Enter 1–8 nonempty lines, up to 200 characters per line, without control characters.'
  });
  Object.assign(TEXT.zh, {
    moomooSourcesEyebrow: '新闻来源',
    moomooSettingsTitle: 'Moomoo 搜索关键词',
    moomooSettingsCopy: '设置要在 Moomoo 公开新闻中搜索的公司或主题。',
    moomooApplyNotice: '保存后用于下一次网页预览与每日新稿；已发送版本保持不变。保存不会发送邮件。',
    moomooQueriesLabel: '搜索关键词',
    moomooQueriesHelp: '每行一个关键词或短语，共 1–8 行，每行最多 200 个字符。',
    moomooQueriesPlaceholder: '美联储\nApple\nNVIDIA',
    moomooSave: '保存关键词',
    moomooReload: '重新加载已保存关键词',
    moomooReloadNotice: '重新加载会用已保存的关键词替换未保存草稿。',
    moomooLoading: '正在加载已保存关键词…',
    moomooLoaded: '已加载保存的关键词。',
    moomooDirty: '有尚未保存的修改。',
    moomooSaving: '正在保存关键词…',
    moomooSaved: '关键词已保存，将用于下一次预览与每日新稿。',
    moomooConflict: '另一管理会话已修改关键词。点击“刷新状态”可保留草稿并读取最新版本；或重新加载已保存关键词以替换草稿。',
    moomooUnavailable: '无法加载关键词或核验保存结果。草稿已保留，请重新加载已保存关键词或刷新状态后再保存。',
    moomooInvalid: '请输入 1–8 行非空关键词，每行最多 200 个字符，且不含控制字符。'
  });
  Object.assign(TEXT.en, {
    keyDatesEyebrow: 'KEY DATES', keyDatesTitle: 'Key dates calendar',
    keyDatesCopy: 'Official dates (Fed, BLS, BEA, SEC) load automatically. Add events the schedules do not cover, rank any event by whether it can move the whole market, and write this month\'s notes. Notes are shown as editorial views. Saving sends no email.',
    keyDatesPublicLink: 'Public calendar file:', keyDatesTableLabel: 'Upcoming key dates',
    keyDatesDate: 'Date', keyDatesEvent: 'Event', keyDatesImportance: 'Importance', keyDatesOrigin: 'Origin',
    keyDatesTime: 'Time (New York, optional)', keyDatesCategory: 'Category', keyDatesStatusLabel: 'Status',
    keyDatesConfirmed: 'Confirmed', keyDatesTentative: 'Tentative', keyDatesTickers: 'Tickers (optional)',
    keyDatesImportance1: '1 · Can move the whole market', keyDatesImportance2: '2 · Secondary', keyDatesImportance3: '3 · Usually ignorable',
    keyDatesTitleZh: 'Chinese title', keyDatesTitleEn: 'English title',
    keyDatesSourceUrl: 'Source link (https, required)', keyDatesSourceName: 'Source name (optional)',
    keyDatesNoteZh: 'This month\'s take, Chinese (editorial, optional)', keyDatesNoteEn: 'This month\'s take, English (editorial, optional)',
    keyDatesFormHelp: 'Official events accept only importance and notes. A note appears only in the edition whose language it is written in.',
    keyDatesAddTitle: 'Add an event', keyDatesEditTitle: 'Edit event', keyDatesAnnotateTitle: 'Rank or annotate an official event',
    keyDatesAdd: 'Add event', keyDatesSave: 'Save changes', keyDatesCancel: 'Cancel editing',
    keyDatesEdit: 'Edit', keyDatesDelete: 'Delete', keyDatesAnnotate: 'Rank / note',
    keyDatesOfficial: 'Official', keyDatesManual: 'Added manually',
    keyDatesDeleteConfirm: 'Delete this manually added event? This cannot be undone.',
    keyDatesLoading: 'Loading key dates…', keyDatesLoaded: '{count} events in the next 180 days.',
    keyDatesEmpty: 'No events in the next 180 days.', keyDatesSaving: 'Saving…', keyDatesSaved: 'Saved.',
    keyDatesConflict: 'Another session changed the calendar. It has been reloaded; check and save again.',
    keyDatesUnavailable: 'The calendar could not be loaded or saved. Try Refresh status.',
    keyDatesInvalid: 'Check the fields: a date, a title and an https source link are required.',
    keyDatesGaps: 'Some official sources could not be read just now: {names}.',
    keyMonthTitle: 'Editor\'s note for the month', keyMonthHelp: 'Shown at the top of the full month view on the first trading day, labelled as an editorial view.',
    keyMonthLabel: 'Month', keyMonthZh: 'Chinese note', keyMonthEn: 'English note', keyMonthSave: 'Save note',
    keyCategory_fomc: 'Fed decision', keyCategory_cpi: 'Inflation (CPI)', keyCategory_nfp: 'Jobs report',
    keyCategory_pce: 'PCE / income', keyCategory_gdp: 'GDP', keyCategory_ppi: 'PPI', keyCategory_jolts: 'JOLTS',
    keyCategory_sec_filing: 'SEC filing', keyCategory_earnings: 'Earnings / company event',
    keyCategory_funding: 'Funding deadline', keyCategory_lockup: 'Lock-up expiry', keyCategory_other: 'Other'
  });
  Object.assign(TEXT.en, {
    picksEyebrow: 'EDITOR\'S PICKS', picksTitle: 'Add a story to the next edition',
    picksCopy: 'Paste a news link you found. The page\'s own title and summary are read and shown to you first; your note appears as an editor\'s note. Each pick goes into the next daily edition once (up to 5 per edition) and expires after 48 hours if unused. Saving sends no email.',
    picksUrl: 'News link (https)', picksRead: 'Read page', picksReading: 'Reading…',
    picksTitleLabel: 'Headline (the page could not be read; enter its title)',
    picksNoteZh: 'Why it matters, Chinese (editor\'s note, optional)', picksNoteEn: 'Why it matters, English (editor\'s note, optional)',
    picksNoteHelp: 'A note appears only in the edition whose language it is written in.',
    picksAdd: 'Add to next edition', picksAdding: 'Adding…', picksListLabel: 'Editor\'s picks',
    picksPreviewOk: 'From the page (shown verbatim in the briefing):',
    picksPreviewUnreadable: 'This page could not be read ({reason}). Enter its headline; the briefing will show the headline only, with the link.',
    picksReason_page_blocked: 'the site blocks automated readers', picksReason_page_unreachable: 'no response',
    picksReason_no_title: 'no title found', picksReason_not_a_web_page: 'not a web page',
    picksInvalidUrl: 'Enter a public https link.', picksNeedRead: 'Read the page first.',
    picksTitleRequired: 'Enter the headline.', picksDuplicate: 'This link is already waiting for the next edition.',
    picksAdded: 'Added. It will appear in the next edition.', picksDeleted: 'Deleted.',
    picksConflict: 'Another session changed the picks. The list has been reloaded; try again.',
    picksUnavailable: 'Picks could not be loaded or saved. Try Refresh status.',
    picksEmpty: 'No picks yet.', picksStatus_pending: 'Waiting for the next edition', picksStatus_used: 'Published {date}',
    picksStatus_expired: 'Expired (not used within 48 hours)', picksHeadlineOnly: 'Headline only',
    picksDelete: 'Delete', picksDeleteConfirm: 'Delete this pick? It will not appear in the briefing.'
  });
  Object.assign(TEXT.zh, {
    picksEyebrow: '编辑推荐', picksTitle: '把一条新闻加进下一期',
    picksCopy: '贴上你看到的新闻链接，系统会先读取网页自己的标题和摘要给你确认；你写的推荐语会标注为编辑推荐。每条推荐只进入下一期日报一次（每期最多 5 条），48 小时内没刊出就自动过期。保存不会发送邮件。',
    picksUrl: '新闻链接（https）', picksRead: '读取网页', picksReading: '正在读取…',
    picksTitleLabel: '标题（网页读不到，请填写原文标题）',
    picksNoteZh: '推荐理由，中文（编辑推荐语，可不填）', picksNoteEn: '推荐理由，英文（编辑推荐语，可不填）',
    picksNoteHelp: '推荐语只出现在对应语言的版本里。',
    picksAdd: '加入下一期', picksAdding: '正在加入…', picksListLabel: '编辑推荐列表',
    picksPreviewOk: '网页上读到的内容（日报中原样照录）：',
    picksPreviewUnreadable: '读不到这个网页（{reason}）。请填写原文标题，日报里这一条只显示标题和链接。',
    picksReason_page_blocked: '网站拦截了程序访问', picksReason_page_unreachable: '没有响应',
    picksReason_no_title: '找不到标题', picksReason_not_a_web_page: '不是网页',
    picksInvalidUrl: '请填写公开的 https 链接。', picksNeedRead: '请先读取网页。',
    picksTitleRequired: '请填写标题。', picksDuplicate: '这个链接已经在等待下一期。',
    picksAdded: '已加入，会出现在下一期。', picksDeleted: '已删除。',
    picksConflict: '另一个会话改过推荐列表，已重新加载，请再试一次。',
    picksUnavailable: '无法加载或保存推荐，请点“刷新状态”。',
    picksEmpty: '还没有推荐。', picksStatus_pending: '等待下一期刊出', picksStatus_used: '已于 {date} 刊出',
    picksStatus_expired: '已过期（48 小时内未刊出）', picksHeadlineOnly: '仅标题',
    picksDelete: '删除', picksDeleteConfirm: '删除这条推荐？删除后不会出现在日报里。'
  });
  Object.assign(TEXT.en, {
    calendarLink: 'Calendar', calendarPageTitle: 'Lévy Quant — Key dates calendar',
    calendarDescription: 'Key dates for U.S. markets: Fed decisions, jobs, inflation, GDP, filing deadlines and company events, ranked by whether they can move the whole market.',
    calendarEyebrow: 'KEY DATES', calendarHeading: 'Market calendar',
    calendarCopy: 'Fed decisions, jobs and inflation data, GDP, filing deadlines and company events, ranked by whether they can move the whole market. All times are New York time.',
    calendarPrevious: 'Previous month', calendarNext: 'Next month', calendarToday: 'Today',
    calendarLegend1: 'Can move the whole market', calendarLegend2: 'Secondary', calendarLegend3: 'Usually ignorable',
    calendarEditorNote: 'Editor\'s view:', calendarLoading: 'Loading the calendar…',
    calendarUnavailable: 'The calendar could not be loaded. Please try again later.',
    calendarGaps: 'Some official sources could not be read just now: {names}.',
    calendarNoEvents: 'No key dates on this day.', calendarTimeUnknown: 'Time not announced',
    calendarTentative: 'Tentative (estimated)', calendarManual: 'Added manually',
    calendarWhy: 'Why it matters (editorial)', calendarNote: 'This month (editorial)',
    calendarSource: 'Source', calendarEt: 'ET', calendarDayEvents: '{count} key dates',
    calendarFootnote: 'Dates come from official schedules (Federal Reserve, BLS, BEA, SEC filing rules) and company announcements; tentative dates are estimates. Rankings, “why it matters” and notes are Lévy Quant editorial views, not investment advice.',
    calendarJsonLink: 'Machine-readable calendar (JSON)',
    calendarSearchLabel: 'Search key dates', calendarJump: 'Go to date', calendarQuery: 'Search',
    calendarQueryPlaceholder: 'CPI, FOMC, NVDA…', calendarFrom: 'From', calendarTo: 'To',
    calendarCategory: 'Category', calendarImportance: 'Importance', calendarAllCategories: 'All categories',
    calendarAllLevels: 'All levels', calendarLevel1: 'Only market-moving', calendarLevel2: 'Market-moving and secondary',
    calendarClear: 'Clear', calendarResults: '{count} matching dates', calendarNoResults: 'No key dates match.',
    calShort_fomc: 'FOMC', calShort_cpi: 'CPI', calShort_nfp: 'Jobs', calShort_pce: 'PCE', calShort_gdp: 'GDP',
    calShort_ppi: 'PPI', calShort_jolts: 'JOLTS', calShort_funding: 'Funding', calShort_lockup: 'Lock-up', calShort_earnings: 'results'
  });
  Object.assign(TEXT.zh, {
    calendarLink: '日历', calendarPageTitle: 'Lévy Quant｜关键日期日历',
    calendarDescription: '美国市场关键日期：美联储决议、就业、通胀、GDP、财报提交截止和公司活动，按能否改变大盘方向分档。',
    calendarEyebrow: '关键日期', calendarHeading: '市场日历',
    calendarCopy: '美联储决议、就业与通胀数据、GDP、财报提交截止和公司活动，按“能不能改变大盘方向”分档。所有时间均为纽约时间。',
    calendarPrevious: '上个月', calendarNext: '下个月', calendarToday: '今天',
    calendarLegend1: '可能改变大盘方向', calendarLegend2: '次一级', calendarLegend3: '基本可以不看',
    calendarEditorNote: '编辑总评：', calendarLoading: '正在加载日历…',
    calendarUnavailable: '暂时无法加载日历，请稍后再试。',
    calendarGaps: '暂时读不到部分官方来源：{names}。',
    calendarNoEvents: '这一天没有关键日期。', calendarTimeUnknown: '时间未公布',
    calendarTentative: '待定（估算）', calendarManual: '手动添加',
    calendarWhy: '为什么重要（编辑观点）', calendarNote: '本月看点（编辑观点）',
    calendarSource: '来源', calendarEt: '纽约时间', calendarDayEvents: '{count} 个关键日期',
    calendarFootnote: '日期来自官方日程（美联储、BLS、BEA、SEC 提交规则）和公司公告；待定日期为估算。排序、“为什么重要”和看点都是 Lévy Quant 的编辑观点，不构成投资建议。',
    calendarJsonLink: '机读日历文件（JSON）',
    calendarSearchLabel: '检索关键日期', calendarJump: '跳到日期', calendarQuery: '搜索',
    calendarQueryPlaceholder: 'CPI、议息、NVDA…', calendarFrom: '开始日期', calendarTo: '结束日期',
    calendarCategory: '分类', calendarImportance: '重要度', calendarAllCategories: '全部分类',
    calendarAllLevels: '全部', calendarLevel1: '只看可能改变大盘方向的', calendarLevel2: '第一档和次一级',
    calendarClear: '清除', calendarResults: '共 {count} 个符合的日期', calendarNoResults: '没有符合条件的关键日期。',
    calShort_fomc: '议息', calShort_cpi: 'CPI', calShort_nfp: '非农', calShort_pce: 'PCE', calShort_gdp: 'GDP',
    calShort_ppi: 'PPI', calShort_jolts: '职位空缺', calShort_funding: '拨款到期', calShort_lockup: '解禁', calShort_earnings: '财报'
  });
  Object.assign(TEXT.zh, {
    keyDatesEyebrow: '关键日期', keyDatesTitle: '关键日期日历',
    keyDatesCopy: '官方日期（美联储、BLS、BEA、SEC）自动读取。可以添加官方日程没有的事件，按“能不能改变大盘方向”给任何事件排重要度，并写本月看点。看点会标注为编辑观点。保存不会发送邮件。',
    keyDatesPublicLink: '公开日历文件：', keyDatesTableLabel: '即将到来的关键日期',
    keyDatesDate: '日期', keyDatesEvent: '事件', keyDatesImportance: '重要度', keyDatesOrigin: '来源类型',
    keyDatesTime: '时间（纽约，可不填）', keyDatesCategory: '分类', keyDatesStatusLabel: '状态',
    keyDatesConfirmed: '已确认', keyDatesTentative: '待定', keyDatesTickers: '股票代码（可不填）',
    keyDatesImportance1: '1 · 可能改变大盘方向', keyDatesImportance2: '2 · 次要', keyDatesImportance3: '3 · 基本可以不看',
    keyDatesTitleZh: '中文标题', keyDatesTitleEn: '英文标题',
    keyDatesSourceUrl: '来源链接（https，必填）', keyDatesSourceName: '来源名称（可不填）',
    keyDatesNoteZh: '本月看点（中文，编辑观点，可不填）', keyDatesNoteEn: '本月看点（英文，编辑观点，可不填）',
    keyDatesFormHelp: '官方事件只能修改重要度和看点。看点只出现在对应语言的版本里。',
    keyDatesAddTitle: '添加事件', keyDatesEditTitle: '编辑事件', keyDatesAnnotateTitle: '给官方事件排重要度或写看点',
    keyDatesAdd: '添加事件', keyDatesSave: '保存修改', keyDatesCancel: '取消编辑',
    keyDatesEdit: '编辑', keyDatesDelete: '删除', keyDatesAnnotate: '重要度 / 看点',
    keyDatesOfficial: '官方', keyDatesManual: '手动添加',
    keyDatesDeleteConfirm: '删除这条手动添加的事件？删除后无法恢复。',
    keyDatesLoading: '正在加载关键日期…', keyDatesLoaded: '未来 180 天共 {count} 个事件。',
    keyDatesEmpty: '未来 180 天没有事件。', keyDatesSaving: '正在保存…', keyDatesSaved: '已保存。',
    keyDatesConflict: '另一个会话改过日历，已重新加载，请检查后再保存。',
    keyDatesUnavailable: '无法加载或保存日历，请点“刷新状态”。',
    keyDatesInvalid: '请检查字段：日期、标题和 https 来源链接为必填。',
    keyDatesGaps: '暂时读不到部分官方来源：{names}。',
    keyMonthTitle: '本月编辑总评', keyMonthHelp: '在每月第一个交易日的完整月度视图顶部显示，并标注为编辑观点。',
    keyMonthLabel: '月份', keyMonthZh: '中文总评', keyMonthEn: '英文总评', keyMonthSave: '保存总评',
    keyCategory_fomc: '美联储决议', keyCategory_cpi: '通胀（CPI）', keyCategory_nfp: '就业报告',
    keyCategory_pce: 'PCE 与收入', keyCategory_gdp: 'GDP', keyCategory_ppi: 'PPI', keyCategory_jolts: '职位空缺',
    keyCategory_sec_filing: 'SEC 文件', keyCategory_earnings: '财报与公司活动',
    keyCategory_funding: '拨款期限', keyCategory_lockup: '限售解禁', keyCategory_other: '其他'
  });
  Object.assign(TEXT.en, {
    adminEmailLoginCopy: 'Sign in with an email verification code. This browser stays signed in for up to eight hours, including after refresh, until you sign out.',
    adminLoginEmailLabel: 'Administrator email',
    adminRequestCode: 'Send verification code',
    adminRequestingCode: 'Requesting code…',
    adminLoginCodeLabel: 'Six-digit verification code',
    adminVerifyCode: 'Verify and sign in',
    adminVerifyingCode: 'Verifying code…',
    adminResendCode: 'Resend code',
    adminResendCountdown: 'Send again in {seconds}s',
    adminCodeRequested: 'If this email has administrator access, a verification code will be sent. Check your inbox and spam folder. Delivery may take about a minute.',
    adminEmailLoginUnavailable: 'Email sign-in is temporarily unavailable. Try again later or use a recovery credential.',
    adminCodeInvalid: 'The code is incorrect or has expired. Try again, or request a new code.',
    adminSessionExpired: 'Your session has expired. Request a new email code to sign in again.',
    adminSigningOut: 'Signing out…',
    adminRestoringSession: 'Checking your saved sign-in…',
    adminSessionRestoreUnavailable: 'Your saved sign-in could not be checked. Try again.',
    adminSessionRetry: 'Try again',
    adminStatusLoading: 'Loading console status…',
    adminStatusUnavailable: 'Console status is temporarily unavailable.',
    adminSubscribersLoading: 'Loading subscriptions…',
    adminSignOutUnavailable: 'Sign-out could not be confirmed. Please try signing out again before leaving this browser.',
    adminSignedOut: 'You have signed out.',
    adminRecoverySummary: 'Use a recovery credential',
    adminFramedNotice: 'This console is embedded in another page, where your browser will not keep the sign-in after a refresh. Open it in its own tab to stay signed in.',
    adminFramedOpen: 'Open the console in a new tab'
  });
  Object.assign(TEXT.zh, {
    adminEmailLoginCopy: '使用邮箱验证码登录。登录状态最长保留 8 小时，刷新页面无需重新验证；退出后会清除会话。',
    adminLoginEmailLabel: '管理员邮箱',
    adminRequestCode: '发送验证码',
    adminRequestingCode: '正在申请验证码…',
    adminLoginCodeLabel: '六位数字验证码',
    adminVerifyCode: '验证并登录',
    adminVerifyingCode: '正在验证…',
    adminResendCode: '重新发送验证码',
    adminResendCountdown: '{seconds} 秒后可重新发送',
    adminCodeRequested: '如果该邮箱具有管理权限，验证码将发送到邮箱。请留意收件箱及垃圾邮件，送达可能需要约一分钟。',
    adminEmailLoginUnavailable: '邮箱登录暂时不可用，请稍后重试或使用恢复凭证。',
    adminCodeInvalid: '验证码不正确或已过期，请重试或重新申请验证码。',
    adminSessionExpired: '管理会话已过期，请重新获取邮箱验证码登录。',
    adminSigningOut: '正在退出登录…',
    adminRestoringSession: '正在检查已保存的登录状态…',
    adminSessionRestoreUnavailable: '暂时无法确认登录状态，请重试。',
    adminSessionRetry: '重试',
    adminStatusLoading: '正在加载后台状态…',
    adminStatusUnavailable: '后台状态暂时无法加载。',
    adminSubscribersLoading: '正在加载订阅列表…',
    adminSignOutUnavailable: '暂时无法确认已退出。离开当前浏览器前，请再次尝试退出登录。',
    adminSignedOut: '已退出登录。',
    adminRecoverySummary: '使用恢复凭证',
    adminFramedNotice: '当前后台嵌在其他页面中，浏览器在这种情况下刷新后不会保留登录状态。请在单独的标签页中打开后台，即可保持登录。',
    adminFramedOpen: '在新标签页打开后台'
  });
  Object.assign(TEXT.en, {
    deliveryEyebrow: 'FORMAL DAILY EDITIONS', deliveryTitle: 'Last 7 days: actual delivery records',
    deliveryCopy: 'SMTP acceptance means the mail server accepted a submission, not that it reached an inbox. Previously accepted submissions are included in the accepted total.',
    deliveryInternalBadge: 'Fixed internal list',
    deliveryInternalPolicy: 'Fixed internal recipients are retained separately, including when public subscribers unsubscribe.',
    deliveryTableLabel: 'Formal daily delivery records', deliveryDate: 'Date', deliveryStatus: 'Delivery status',
    deliveryPlanned: 'Planned', deliveryAccepted: 'SMTP accepted', deliveryRejected: 'Rejected',
    deliveryUncertain: 'Uncertain', deliveryReserved: 'Reserved, unconfirmed', deliveryPending: 'Pending attempt',
    deliverySkipped: 'Skipped: unsubscribed', deliveryInternal: 'Fixed internal', deliveryAlreadyAccepted: 'Previously accepted',
    deliveryUnknownCopy: '— means unknown. Historical counts may be incomplete; workflow success is never used to invent delivery counts.',
    deliveryRunsEyebrow: 'WORKFLOW DETAILS', deliveryRunsTitle: 'Workflow runs by mode',
    deliveryRunsCopy: 'Preview, preview email and SMTP tests are separate from formal daily delivery. A successful workflow describes the process result only.',
    deliveryRunsTableLabel: 'Workflow run details', deliveryRun: 'Run', deliveryMode: 'Mode',
    deliveryWorkflowResult: 'Workflow result', deliveryBusinessResult: 'Recorded task result',
    deliveryCounts: 'Recorded counts', deliveryDiagnostic: 'Diagnostic', deliveryLoading: 'Loading delivery records…',
    deliveryUnavailable: 'Delivery records are temporarily unavailable. Refresh status to try again; other dashboard controls remain available.',
    deliveryNoEditions: 'No formal daily editions were recorded in this seven-day window.',
    deliveryNoRuns: 'No workflow runs were recorded in this report.',
    deliveryRunsUnavailable: 'Live workflow history is unavailable. Saved run records may be incomplete.',
    deliveryLegacyCounts: 'Historical counts incomplete', deliveryUnknown: 'Unknown',
    deliveryModeSend: 'Formal send', deliveryModePreview: 'Preview only',
    deliveryModePreviewEmail: 'Preview email to sender', deliveryModeSmtpTest: 'SMTP self-test',
    deliveryModeUnknown: 'Historical mode unknown', deliveryWorkflowSuccess: 'Workflow succeeded; not proof of delivery',
    deliveryWorkflowFailed: 'Workflow failed', deliveryWorkflowUnknown: 'Workflow result unknown',
    deliveryResultRunning: 'Processing', deliveryResultCompleted: 'Task processed',
    deliveryResultFailed: 'Task failed', deliveryNeedsAttention: 'Needs review',
    deliveryAllAccepted: 'SMTP acceptance recorded', deliveryPrepared: 'Prepared; submission pending',
    deliveryNoRecipients: 'No planned recipients', deliveryUncertainStatus: 'Submission outcome uncertain',
    deliveryEditionCompleted: 'Submission attempts completed', deliveryWorkflowNeutral: 'Workflow ended: neutral',
    deliveryWorkflowStale: 'Workflow result stale', deliveryWorkflowStartupFailed: 'Workflow could not start',
    capacityWarning: 'Recipient count is approaching the {limit}-address limit: about {count} (largest of the formal editions in the last 7 days and confirmed public subscribers). If the combined list goes above {limit}, the whole daily send stops and no one receives that edition. Plan the move to a dedicated email service now.',
    capacityCritical: 'Recipient count has reached the {limit}-address limit: about {count}. If the combined list is above {limit}, the next daily send will stop before any email is sent. Move to a dedicated email service, or reduce the list, before the next edition.'
  });
  Object.assign(TEXT.zh, {
    deliveryEyebrow: '正式日报投递', deliveryTitle: '最近 7 天：实际投递记录',
    deliveryCopy: 'SMTP 接受表示邮件服务器已接受提交，不代表已进入收件箱。“此前已接受”已包含在接受总数内，不重复相加。',
    deliveryInternalBadge: '固定内部名单',
    deliveryInternalPolicy: '固定内部收件人独立保留，不随公开订阅者退订而移除。',
    deliveryTableLabel: '正式日报投递记录', deliveryDate: '日期', deliveryStatus: '投递状态',
    deliveryPlanned: '计划人数', deliveryAccepted: 'SMTP 接受', deliveryRejected: '明确失败',
    deliveryUncertain: '结果不确定', deliveryReserved: '预约未确认', deliveryPending: '等待尝试',
    deliverySkipped: '退订跳过', deliveryInternal: '固定内部', deliveryAlreadyAccepted: '此前已接受',
    deliveryUnknownCopy: '— 表示未知。历史计数可能不完整，不会根据工作流成功推算投递人数。',
    deliveryRunsEyebrow: '工作流明细', deliveryRunsTitle: '按运行模式查看工作流',
    deliveryRunsCopy: '仅预览、预览邮件和 SMTP 自测与正式日报投递分别列示。工作流成功只表示流程结果。',
    deliveryRunsTableLabel: '工作流运行明细', deliveryRun: '运行', deliveryMode: '模式',
    deliveryWorkflowResult: '流程结果', deliveryBusinessResult: '已记录任务结果',
    deliveryCounts: '已记录计数', deliveryDiagnostic: '诊断', deliveryLoading: '正在加载投递记录…',
    deliveryUnavailable: '投递看板暂时不可用，请刷新状态重试；其他后台功能仍可使用。',
    deliveryNoEditions: '最近七天尚无已记录的正式日报。', deliveryNoRuns: '此报表尚无工作流运行记录。',
    capacityWarning: '收件人数接近 {limit} 人上限：约 {count} 人（取最近 7 天正式日报计划人数与已确认公开订阅者中的较大值）。合并名单超过 {limit} 人时，当天日报会整体停止发送，所有人都收不到。请现在开始准备迁移到专业邮件服务。',
    capacityCritical: '收件人数已达到 {limit} 人上限：约 {count} 人。合并名单超过 {limit} 人时，下一期日报会在发出任何邮件前停止。请在下一期之前迁移到专业邮件服务，或缩减名单。',
    deliveryRunsUnavailable: '暂时无法读取实时工作流历史，以下已保存运行记录可能不完整。',
    deliveryLegacyCounts: '历史计数不完整', deliveryUnknown: '未知',
    deliveryModeSend: '正式发送', deliveryModePreview: '仅预览', deliveryModePreviewEmail: '预览邮件（仅发件人）',
    deliveryModeSmtpTest: 'SMTP 自测', deliveryModeUnknown: '历史模式未知',
    deliveryWorkflowSuccess: '流程成功（不代表送达）', deliveryWorkflowFailed: '流程失败',
    deliveryWorkflowUnknown: '流程结果未知', deliveryResultRunning: '处理中',
    deliveryResultCompleted: '任务已处理', deliveryResultFailed: '任务失败', deliveryNeedsAttention: '需要核验',
    deliveryAllAccepted: '已记录 SMTP 接受', deliveryPrepared: '已准备，等待提交',
    deliveryNoRecipients: '无计划收件人', deliveryUncertainStatus: '提交结果不确定',
    deliveryEditionCompleted: '投递尝试已结束', deliveryWorkflowNeutral: '流程结束（中性结果）',
    deliveryWorkflowStale: '流程结果已过期', deliveryWorkflowStartupFailed: '流程未能启动'
  });
  Object.assign(TEXT.en, {
    archiveLink: 'Archive', archivePageTitle: 'Lévy Quant — Published editions',
    archiveDescription: 'Browse published Lévy Quant briefings by month and search the full text of a selected month.',
    archiveEyebrow: 'THE PUBLIC ARCHIVE', archiveHeading: 'Published editions',
    archiveCopy: 'Browse published Lévy Quant briefings by month, or search the full text of a selected month.',
    archiveVersionNote: 'Each date keeps its first published edition.',
    archiveFiltersLabel: 'Find a published edition', archiveMonthLabel: 'Month',
    archiveQueryLabel: "Search this month's full text", archiveQueryPlaceholder: 'Company, topic or keyword',
    archiveSearch: 'Search month', archiveSearchScope: 'Full-text search covers only the selected month. Leave the keyword blank to browse that month.',
    archiveDateLabel: 'Or open an exact date', archiveOpenDate: 'Open date', archiveRetry: 'Reload archive',
    archiveResultsEyebrow: 'PUBLISHED EDITIONS', archiveResultsHeading: 'Browse the archive',
    archivePagesLabel: 'Archive result pages', archivePrevious: 'Previous', archiveNext: 'Next',
    archiveReaderEyebrow: 'PUBLISHED BRIEFING', archiveShareLink: 'Link to this edition',
    archivePreviewTitle: 'Published Lévy Quant briefing', archiveLoadingMonths: 'Loading published months…',
    archiveIndexUnavailable: 'The archive index is temporarily unavailable. Reload it to try again.',
    archiveEmpty: 'No published editions are available yet.', archiveNoMonths: 'No published months',
    archiveMonthsUnavailable: 'Months unavailable', archiveLoadingResults: 'Searching the selected month…',
    archiveReadyPrompt: 'Choose a month and search to browse its published editions.',
    archiveNoResults: 'No published editions match these filters in the selected month.',
    archiveResultCount: 'Showing {first}–{last} of {total} published editions · {month}',
    archiveSearchUnavailable: 'This month could not be searched. Please try again.',
    archiveQueryInvalid: 'Enter a keyword of up to 100 characters without control characters.',
    archiveMonthRequired: 'Choose a published month before searching.', archivePage: 'Page {page}',
    archiveOpening: 'Opening the published edition…', archiveEditionNotFound: 'No published edition was found for this date.',
    archiveEditionUnavailable: 'This published edition is temporarily unavailable. Please try again.',
    archiveDateInvalid: 'Choose a valid calendar date.', archiveNoExcerpt: 'Open this edition to read the full briefing.'
  });
  Object.assign(TEXT.zh, {
    archiveLink: '往期简报', archivePageTitle: 'Lévy Quant｜往期简报',
    archiveDescription: '按月浏览已公开的 Lévy Quant 简报，并搜索所选月份的全文。',
    archiveEyebrow: '公开简报归档', archiveHeading: '已公开的简报',
    archiveCopy: '浏览已公开的 Lévy Quant 晨间简报，按月查看，也可搜索所选月份的全文。',
    archiveVersionNote: '每个日期保留首次公开版本。',
    archiveFiltersLabel: '查找已公开的简报', archiveMonthLabel: '月份',
    archiveQueryLabel: '搜索该月简报全文', archiveQueryPlaceholder: '公司、主题或关键词',
    archiveSearch: '搜索该月', archiveSearchScope: '全文搜索仅覆盖所选月份；不填关键词即可浏览该月简报。',
    archiveDateLabel: '或按准确日期打开', archiveOpenDate: '打开日期', archiveRetry: '重新加载归档',
    archiveResultsEyebrow: '已公开的简报', archiveResultsHeading: '浏览往期简报',
    archivePagesLabel: '归档结果分页', archivePrevious: '上一页', archiveNext: '下一页',
    archiveReaderEyebrow: '公开简报全文', archiveShareLink: '本期分享链接',
    archivePreviewTitle: 'Lévy Quant 公开简报全文', archiveLoadingMonths: '正在加载归档月份…',
    archiveIndexUnavailable: '暂时无法读取归档月份，请重新加载后重试。',
    archiveEmpty: '目前还没有已公开的简报。', archiveNoMonths: '暂无归档月份',
    archiveMonthsUnavailable: '月份暂不可用', archiveLoadingResults: '正在搜索所选月份…',
    archiveReadyPrompt: '请选择月份并搜索，浏览该月已公开的简报。',
    archiveNoResults: '所选月份没有符合条件的已公开简报。',
    archiveResultCount: '{month} · 共 {total} 期，显示第 {first}–{last} 期',
    archiveSearchUnavailable: '暂时无法搜索该月，请稍后重试。',
    archiveQueryInvalid: '请输入不超过 100 个字符且不含控制字符的关键词。',
    archiveMonthRequired: '搜索前请先选择归档月份。', archivePage: '第 {page} 页',
    archiveOpening: '正在打开公开简报…', archiveEditionNotFound: '这个日期没有找到已公开的简报。',
    archiveEditionUnavailable: '暂时无法读取这期公开简报，请稍后重试。',
    archiveDateInvalid: '请选择有效的日历日期。', archiveNoExcerpt: '打开本期即可阅读全文。'
  });
  Object.assign(TEXT.en, {
    navLatest: 'Latest', navSubscribe: 'Subscribe',
    heroSubscribeCta: 'Get the morning briefing', heroReadCta: 'Read the latest edition',
    highlightsHeading: 'Today’s highlights', readFullEdition: 'Read the full edition',
    highlightsNoticeBilingual: 'A selection from this edition. The full briefing runs in English, followed by Simplified Chinese.',
    highlightsNoticeEnglish: 'A selection from this edition. The full briefing is in English.',
    highlightsMore: '+{count} more in the full edition',
    skipToEdition: 'Skip to the latest edition', datelineCity: 'New York',
    mastheadTagline: 'Macro · U.S. Equities · Quantitative Research', primaryNavLabel: 'Primary',
    footerNavLabel: 'Footer', footerMainSite: 'Lévy Quant main site', factWhenLabel: 'Delivered', factLanguageLabel: 'Languages',
    factLanguageValue: 'English, then 简体中文', factPriceLabel: 'Price', leadLabel: 'Lead story'
  });
  Object.assign(TEXT.zh, {
    navLatest: '最新一期', navSubscribe: '订阅',
    heroSubscribeCta: '订阅晨间简报', heroReadCta: '阅读最新一期',
    highlightsHeading: '本期要点', readFullEdition: '阅读本期全文',
    highlightsNoticeBilingual: '节选自本期简报。完整版先英文，后简体中文。',
    highlightsNoticeEnglish: '节选自本期简报。本期正文为英文。',
    highlightsMore: '完整版另有 {count} 条',
    skipToEdition: '跳到最新一期', datelineCity: '纽约',
    mastheadTagline: '宏观 · 美股 · 量化研究', primaryNavLabel: '主导航',
    footerNavLabel: '页脚导航', footerMainSite: 'Lévy Quant 主站', factWhenLabel: '送达', factLanguageLabel: '语言',
    factLanguageValue: '先英文，后简体中文', factPriceLabel: '价格', leadLabel: '头条'
  });
  Object.assign(TEXT.en, {
    subscriberTableLabel: 'Subscriber list and status controls',
    subscriberStatusHelp: 'Changes take effect only after Save. Opted-out or protected records cannot be reactivated here.',
    subscriberAddTitle: 'Add subscribers', subscriberEmailsLabel: 'Email address or list',
    subscriberEmailsPlaceholder: 'reader@example.com\nanother@example.com',
    subscriberEmailsHelp: 'Enter 1–100 addresses, separated by lines, spaces, commas or semicolons. Chinese punctuation is also accepted.',
    subscriberInitialStatus: 'Initial status', subscriberAddButton: 'Add subscribers', subscriberAdding: 'Adding…',
    subscriberConsent: 'I confirm that every address above has already agreed to receive Lévy Quant emails.',
    subscriberRowConsent: 'This recipient has already agreed to receive Lévy Quant emails.',
    subscriberAddHelp: 'This action sends no email. Pending entries do not receive the briefing. Existing addresses and fixed internal recipients are skipped.',
    subscriberSave: 'Save', subscriberSaving: 'Saving…', subscriberUnsaved: 'Not saved', subscriberLocked: 'Protected status · read only',
    subscriberStatusFor: 'Subscription status for {email}', subscriberSaveFor: 'Save subscription status for {email}',
    subscriberConsentFor: 'Prior email consent for {email}',
    subscriberEmailsInvalid: 'Enter valid plain email addresses. The whole batch must be valid before saving.',
    subscriberTooMany: 'Use at most 100 addresses in one batch.', subscriberReady: '{count} addresses ready.',
    subscriberConsentRequired: 'Confirm prior consent before selecting Confirmed.',
    subscriberAdded: 'Added: {added}. Skipped existing, duplicate or fixed internal addresses: {skipped}. No email was sent.',
    subscriberStatusSaved: 'Subscription status saved.',
    subscriberSavedRefreshFailed: 'Saved, but the list could not be refreshed. Use Refresh status to check the saved result before trying again.',
    subscriberAddRefreshFailed: 'Added: {added}; skipped: {skipped}. Saved, but the list could not be refreshed. Use Refresh status to check it.',
    subscriberSaveFailed: 'The saved result could not be confirmed. Refresh the list before trying again.',
    subscriberConflict: 'This record is protected, opted out, or currently being delivered. Refresh the list; its status was not changed here.',
    subscriberCapacity: 'The subscriber limit has been reached. This change was not saved.',
    subscriberNotFound: 'This subscription was not found. Refresh the list before trying again.',
    subscriberBatchTooLarge: 'This batch is too large. Use fewer addresses and try again.'
  });
  Object.assign(TEXT.zh, {
    subscriberTableLabel: '订阅名单和状态管理',
    subscriberStatusHelp: '修改后需点击“保存”才会生效。已退订或受保护的记录不能在此重新激活。',
    subscriberAddTitle: '添加订阅者', subscriberEmailsLabel: '单个或批量邮箱',
    subscriberEmailsPlaceholder: 'reader@example.com\nanother@example.com',
    subscriberEmailsHelp: '每批 1–100 个邮箱，可用换行、空格、逗号或分号分隔，也支持中文标点。',
    subscriberInitialStatus: '初始状态', subscriberAddButton: '添加订阅者', subscriberAdding: '正在添加…',
    subscriberConsent: '我确认以上每位收件人均已事先同意接收 Lévy Quant 邮件。',
    subscriberRowConsent: '对方已事先同意接收 Lévy Quant 邮件。',
    subscriberAddHelp: '此操作不发送邮件。待确认记录不会接收日报；已有、重复和固定内部地址会跳过。',
    subscriberSave: '保存', subscriberSaving: '正在保存…', subscriberUnsaved: '尚未保存', subscriberLocked: '受保护状态 · 只读',
    subscriberStatusFor: '{email} 的订阅状态', subscriberSaveFor: '保存 {email} 的订阅状态',
    subscriberConsentFor: '{email} 的邮件接收同意确认',
    subscriberEmailsInvalid: '请输入有效的普通邮箱地址；整批邮箱均有效后才可保存。',
    subscriberTooMany: '每批最多 100 个邮箱。', subscriberReady: '已准备好 {count} 个邮箱。',
    subscriberConsentRequired: '设为“已确认”前，请确认已获得对方同意。',
    subscriberAdded: '已添加 {added} 个；跳过已有、重复或固定内部地址 {skipped} 个。未发送邮件。',
    subscriberStatusSaved: '订阅状态已保存。',
    subscriberSavedRefreshFailed: '已保存，但暂时无法刷新列表。请先点击“刷新状态”核对结果，再尝试修改。',
    subscriberAddRefreshFailed: '已添加 {added} 个、跳过 {skipped} 个；已保存，但暂时无法刷新列表，请点击“刷新状态”核对。',
    subscriberSaveFailed: '暂时无法确认保存结果，请先刷新名单核对后再重试。',
    subscriberConflict: '该记录受保护、已退订或正在投递；本次未修改其状态，请刷新名单。',
    subscriberCapacity: '订阅人数已达上限，本次修改未保存。',
    subscriberNotFound: '未找到该订阅记录，请刷新名单后重试。',
    subscriberBatchTooLarge: '本批内容过大，请减少邮箱数量后重试。'
  });
  Object.assign(TEXT.en, {
    subscriberUnsubscribeConfirm: 'Unsubscribe {email}? This stops future briefings for this address.',
    subscriberUnsubscribing: 'Unsubscribing…', subscriberUnsubscribed: 'This address has been unsubscribed.',
    subscriberUnsubscribeFor: 'Unsubscribe {email}',
    subscriberExport: 'Export CSV', subscriberExporting: 'Preparing CSV…',
    subscriberExportHelp: 'Export the saved list with spreadsheet-safe escaping; import it here to restore the original addresses.',
    subscriberExported: 'CSV download prepared from the saved list.',
    subscriberExportFailed: 'The CSV export could not be prepared. Please try again.',
    subscriberImportTitle: 'Import a file', subscriberImportFile: 'CSV or TXT file',
    subscriberImportButton: 'Import CSV', subscriberImporting: 'Importing…',
    subscriberImportHelp: 'Use a UTF-8 CSV or TXT file, with or without BOM, up to 28 KiB and 100 addresses. Use an email column or one address per line. Only email addresses are imported; choose their initial status below.',
    subscriberImportConsent: 'I confirm that every recipient in this file has already agreed to receive Lévy Quant emails.',
    subscriberImportNote: 'Choosing a file does not add anyone. Click Import CSV to save. This action sends no email; existing and protected records are not reactivated.',
    subscriberFileReading: 'Reading the selected file…',
    subscriberFileReady: 'File ready. Review the initial status, then click Import CSV.',
    subscriberFileSelected: '{name} · {bytes} bytes',
    subscriberChooseFile: 'Choose a CSV or TXT file first.',
    subscriberFileType: 'Choose a .csv or .txt file encoded as UTF-8.',
    subscriberFileEncoding: 'The file could not be read as valid UTF-8. Save it as UTF-8 and choose it again.',
    subscriberFileTooLarge: 'The file or encoded request is too large. Use a file of at most 28 KiB with fewer addresses.',
    subscriberFileEmpty: 'The selected file is empty.',
    subscriberCsvInvalid: 'The CSV could not be imported. Check its email column, rows and quotation marks; no entries from this batch were added.'
  });
  Object.assign(TEXT.zh, {
    subscriberUnsubscribeConfirm: '确定取消 {email} 的订阅吗？该地址将不再接收后续日报。',
    subscriberUnsubscribing: '正在取消订阅…', subscriberUnsubscribed: '已取消该地址的订阅。',
    subscriberUnsubscribeFor: '取消 {email} 的订阅',
    subscriberExport: '导出 CSV', subscriberExporting: '正在准备 CSV…',
    subscriberExportHelp: '导出已保存的名单，并对表格公式做安全转义；可在本页导回以还原原始地址。',
    subscriberExported: '已按保存的名单准备 CSV 下载。',
    subscriberExportFailed: '暂时无法准备 CSV 导出，请重试。',
    subscriberImportTitle: '从文件导入', subscriberImportFile: 'CSV 或 TXT 文件',
    subscriberImportButton: '导入 CSV', subscriberImporting: '正在导入…',
    subscriberImportHelp: '支持 UTF-8 的 CSV 或 TXT 文件，可含 BOM，最大 28 KiB、100 个邮箱。使用 email 列或每行一个邮箱；仅导入邮箱，初始状态由下方选择决定。',
    subscriberImportConsent: '我确认文件中的每位收件人均已事先同意接收 Lévy Quant 邮件。',
    subscriberImportNote: '选择文件不会添加任何人。点击“导入 CSV”才会保存；此操作不发送邮件，也不会重新激活已有或受保护的记录。',
    subscriberFileReading: '正在读取所选文件…',
    subscriberFileReady: '文件已就绪。请核对初始状态后点击“导入 CSV”。',
    subscriberFileSelected: '{name} · {bytes} 字节',
    subscriberChooseFile: '请先选择 CSV 或 TXT 文件。',
    subscriberFileType: '请选择 UTF-8 编码的 .csv 或 .txt 文件。',
    subscriberFileEncoding: '无法按有效 UTF-8 读取文件，请另存为 UTF-8 后重新选择。',
    subscriberFileTooLarge: '文件或编码后的请求过大。请使用不超过 28 KiB 的文件，并减少邮箱数量。',
    subscriberFileEmpty: '所选文件为空。',
    subscriberCsvInvalid: 'CSV 未能导入，请检查 email 列、各行内容和引号。本批没有添加任何记录。'
  });
  const DELIVERY_COUNT_FIELDS = [
    ['recipient_count', 'deliveryPlanned'], ['accepted', 'deliveryAccepted'], ['rejected', 'deliveryRejected'],
    ['uncertain', 'deliveryUncertain'], ['reserved', 'deliveryReserved'], ['pending', 'deliveryPending'],
    ['skipped_unsubscribed', 'deliverySkipped'], ['internal_count', 'deliveryInternal'],
    ['already_accepted', 'deliveryAlreadyAccepted']
  ];
  const DELIVERY_ERROR_TYPES = new Set(['Exception', 'RuntimeError', 'ValueError', 'TypeError',
    'ConfigurationError', 'EditorError', 'EditorValidationError', 'StateError', 'StateConflict',
    'DeliveryError', 'DeliveryUncertain', 'SourceSettingsError', 'AdminAuthError']);
  const DELIVERY_ERROR_CODES = new Set(['execution_failed', 'configuration_failed', 'source_failed',
    'editor_failed', 'editor_validation_failed', 'state_failed', 'smtp_failed', 'unknown_error']);
  const STATE_KEYS = {
    pending: 'statePending', confirmed: 'stateConfirmed', seeded: 'stateSeeded',
    suppressed: 'stateSuppressed', unsubscribed: 'stateUnsubscribed',
    queued: 'stateQueued', in_progress: 'stateInProgress', completed: 'stateCompleted',
    success: 'stateSuccess', failure: 'stateFailure', cancelled: 'stateCancelled',
    skipped: 'stateSkipped', timed_out: 'stateTimedOut', waiting: 'stateWaiting',
    requested: 'stateRequested', action_required: 'stateActionRequired'
  };
  const MOOMOO_QUERY_CONTROL_CHARS = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u;
  const MOOMOO_MAX_QUERIES = 8; // Must equal levyquant.moomoo.MAX_QUERIES.
  let language = 'en';
  let adminToken = '';
  let adminCookieSession = false;
  let adminSessionRestoring = false;
  let adminRefreshSequence = 0;
  let adminGeneration = 0;
  let emailLoginSequence = 0;
  let emailLoginTimer = null;
  let emailLogin = emptyEmailLogin();
  let recoveryLoginBusy = false;
  let logoutBusy = false;
  let previewTimer = null;
  let moomooLoadSequence = 0;
  let deliveryLoadSequence = 0;
  let moomooSettings = emptyMoomooSettings();
  const KEY_DATE_CATEGORIES = ['fomc', 'cpi', 'nfp', 'pce', 'gdp', 'ppi', 'jolts', 'sec_filing', 'earnings', 'funding', 'lockup', 'other'];
  let keyDates = emptyKeyDates();
  let keyDatesSequence = 0;
  const currentMessages = new Map();
  const pendingSubscriberActions = new Set();
  const subscriberRowDrafts = new Map();
  let subscriberAdd = emptySubscriberAdd();
  let subscriberImport = emptySubscriberImport();
  let subscriberExport = {busy: false, message: '', error: false};
  let subscriberLoadSequence = 0;
  const archiveState = {months: [], month: '', query: '', date: '', results: null, selected: null,
    indexLoading: true, indexError: '', searching: false, searchError: '', opening: false, openError: ''};
  let archiveIndexSequence = 0, archiveSearchSequence = 0, archiveOpenSequence = 0;
  let archiveSearchController = null, archiveOpenController = null;
  const view = {
    edition: null, signupEnabled: false, signupSubmitting: false, flow: null,
    subscribers: [], subscribersLoading: false, subscribersUnavailable: false,
    runs: [], runsUnavailable: false, adminStatus: null, adminStatusUnavailable: false,
    deliveryReport: null, deliveryReportState: 'idle'
  };
  function t(key, values = {}) {
    const value = TEXT[language][key] || TEXT.en[key] || key;
    return value.replace(/\{(\w+)\}/g, (_, name) => String(values[name] == null ? '' : values[name]));
  }
  // Every new visit opens in English. Chinese lasts only for this tab's visit
  // (sessionStorage); ?lang=zh opens Chinese for this visit only. The old
  // permanent localStorage key is cleared on load.
  function preferredLanguage() {
    try { localStorage.removeItem(LANGUAGE_KEY); } catch { /* Nothing to clear. */ }
    let query = null;
    try { query = new URLSearchParams(location.search).get('lang'); } catch { /* No query. */ }
    if (query === 'en' || query === 'zh') {
      try { sessionStorage.setItem(LANGUAGE_KEY, query); } catch { /* This page view only. */ }
      return query;
    }
    try {
      if (sessionStorage.getItem(LANGUAGE_KEY) === 'zh') return 'zh';
    } catch { /* Language choice also works when browser storage is disabled. */ }
    return 'en';
  }
  function setLanguage(next, save = false) {
    if (!['en', 'zh'].includes(next)) return;
    language = next;
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en';
    for (const node of document.querySelectorAll('[data-i18n]')) node.textContent = t(node.getAttribute('data-i18n'));
    for (const attribute of ['aria-label', 'placeholder', 'title', 'content']) {
      for (const node of document.querySelectorAll('[data-i18n-' + attribute + ']')) {
        node.setAttribute(attribute, t(node.getAttribute('data-i18n-' + attribute)));
      }
    }
    // Slider: EN on the left (unchecked), 中 on the right (checked).
    for (const toggle of document.querySelectorAll('[data-language-toggle]')) {
      toggle.setAttribute('aria-checked', String(language === 'zh'));
    }
    if (save) {
      try { sessionStorage.setItem(LANGUAGE_KEY, language); } catch { /* This page view only. */ }
      // Drop a ?lang= from the address so a reload keeps the visitor's choice.
      try {
        const url = new URL(location.href);
        if (url.searchParams.has('lang') && history.replaceState) {
          url.searchParams.delete('lang');
          history.replaceState(history.state, '', url.pathname + url.search + url.hash);
        }
      } catch { /* Address left as is. */ }
    }
    renderDynamic();
    for (const [id, entry] of currentMessages) paintMessage(id, entry);
  }
  function errorFor(key, status) {
    const error = new Error(t(key));
    error.i18nKey = key;
    if (status) error.status = status;
    return error;
  }
  function hasAdminSession() {
    return adminCookieSession || !!adminToken;
  }
  async function api(path, {method = 'GET', body, admin = false, signal} = {}) {
    const sessionGeneration = adminGeneration;
    const headers = {'Accept': 'application/json'};
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (admin && adminToken) headers.Authorization = 'Bearer ' + adminToken;
    const response = await fetch(path, {method, headers, credentials: 'same-origin', cache: 'no-store', ...(signal ? {signal} : {}), ...(body === undefined ? {} : {body: JSON.stringify(body)})});
    if (admin && sessionGeneration !== adminGeneration) {
      const stale = errorFor('msgStaleSession');
      stale.stale = true;
      throw stale;
    }
    let data;
    try { data = await response.json(); } catch { throw errorFor('msgServiceUnavailable'); }
    if (admin && sessionGeneration !== adminGeneration) {
      const stale = errorFor('msgStaleSession');
      stale.stale = true;
      throw stale;
    }
    if (!response.ok) {
      const sessionExpired = admin && response.status === 401 && (adminCookieSession || adminToken.startsWith('lq_session_'));
      if (admin && response.status === 401) {
        clearAdminSession();
        message(sessionExpired ? 'admin-email-login-status' : 'login-status',
          sessionExpired ? 'adminSessionExpired' : 'msgInvalidAdmin', true);
      }
      const failure = errorFor(sessionExpired ? 'adminSessionExpired' : response.status === 401 ? 'msgInvalidAdmin' : response.status === 429 ? 'msgRateLimited' :
        response.status === 503 ? 'msgTemporaryUnavailable' : 'msgOperationFailed', response.status);
      if (path === '/api/admin/subscribers' && ['invalid_request', 'invalid_subscriber_csv', 'subscriber_status_conflict', 'subscriber_capacity', 'subscriber_not_found'].includes(data?.error)) {
        failure.subscriberCode = data.error;
      }
      if (path === '/api/admin/editor-picks' && typeof data?.error === 'string') failure.pickCode = data.error;
      throw failure;
    }
    return data;
  }
  function paintMessage(id, entry) {
    const node = $(id);
    if (!node) return;
    node.textContent = entry.key ? t(entry.key, entry.values) : '';
    node.classList.toggle('error', entry.error);
    node.classList.toggle('success', !entry.error && !!entry.key);
  }
  function message(id, key, error = false, values = {}) {
    const entry = {key, error, values};
    currentMessages.set(id, entry);
    paintMessage(id, entry);
  }
  function showError(id, error) {
    message(id, error.i18nKey || 'msgOperationFailed', true);
  }
  function renderPublicState() {
    if (!$('signup-button')) return;
    const edition = view.edition;
    const highlights = edition?.html ? editionHighlights(edition.html, language) : null;
    const useHighlights = Boolean(highlights?.shown);
    $('edition-heading').textContent = t(useHighlights ? 'highlightsHeading' : edition ? 'publicEditionFallback' : 'publicPreviewEmptyHeading');
    $('edition-date').textContent = edition ? (validArchiveDate(edition.date) ? archiveDateLabel(edition.date) : edition.date || '') : t('comingSoon');
    $('edition-notice').textContent = t(useHighlights ? (highlights.bilingual ? 'highlightsNoticeBilingual' : 'highlightsNoticeEnglish')
      : edition ? 'publicPreviewNotice' : 'publicPreviewPreparing');
    const languageNote = document.querySelector('#preview .content-language-note');
    if (languageNote) languageNote.hidden = useHighlights;
    if (useHighlights) renderHighlights(highlights);
    $('edition-highlights').hidden = !useHighlights;
    const fullLink = $('edition-full-link');
    fullLink.hidden = !edition || !validArchiveDate(edition.date);
    if (!fullLink.hidden) fullLink.href = '/archive?date=' + encodeURIComponent(edition.date);
    $('signup-button').disabled = !view.signupEnabled || view.signupSubmitting;
    $('signup-button').textContent = t(view.signupSubmitting ? 'signupSubmitting' : view.signupEnabled ? 'signupOpen' : 'signupClosed');
  }
  function renderFlow() {
    const flow = view.flow;
    if (!flow) return;
    $('flow-title').textContent = t(flow.unsubscribe ? 'flowTitleUnsubscribe' : 'flowTitleConfirm');
    $('flow-description').textContent = t(flow.unsubscribe ? 'flowDescriptionUnsubscribe' : 'flowDescriptionConfirm');
    $('flow-button').textContent = t(flow.unsubscribe ? 'flowButtonUnsubscribe' : 'flowButtonConfirm');
    $('flow-button').disabled = !flow.id || !flow.token || flow.busy || flow.completed;
  }
  function renderDateline() {
    const node = $('masthead-date');
    if (!node) return;
    const now = new Date();
    node.dateTime = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York'}).format(now);
    node.textContent = new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-US',
      matchMedia('(max-width: 640px)').matches
        ? {weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', timeZone: 'America/New_York'}
        : {weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', timeZone: 'America/New_York'}).format(now);
  }
  function renderDynamic() {
    renderDateline();
    if (document.body.dataset.page === 'archive') {
      renderArchive();
    } else if (document.body.dataset.page === 'calendar') {
      renderCalendar();
    } else if (document.body.dataset.page === 'admin') {
      if (view.adminStatus) renderAdminStatus();
      renderSubscribers();
      renderDeliveryReport();
      renderMoomooSettings();
      renderKeyDates();
      renderPicks();
      renderEmailLogin();
    } else {
      renderPublicState();
      renderFlow();
    }
  }
  const HIGHLIGHT_LIMIT = 7, HIGHLIGHT_PER_SECTION = 3;
  const highlightCache = new Map();
  function safeSourceUrl(value) {
    try {
      const url = new URL(value);
      return ['http:', 'https:'].includes(url.protocol) ? url.href : '';
    } catch { return ''; }
  }
  function editionHighlights(html, lang) {
    const cacheKey = lang + '\u0000' + html;
    if (highlightCache.has(cacheKey)) return highlightCache.get(cacheKey);
    // DOMParser documents are inert: scripts do not run and nothing is fetched.
    const parsed = new DOMParser().parseFromString(html, 'text/html');
    const chinese = parsed.querySelector('[data-digest-language="zh-CN"]');
    const root = (lang === 'zh' && chinese) || parsed.querySelector('[data-digest-language="en"]') || parsed.body;
    const sections = [];
    let total = 0, shown = 0;
    for (const heading of root.querySelectorAll('h2')) {
      const cell = heading.closest('tr')?.nextElementSibling?.querySelector(':scope > td');
      if (!cell) continue;
      const items = [];
      for (const block of cell.querySelectorAll(':scope > div')) {
        const paragraphs = Array.from(block.querySelectorAll(':scope > p'));
        const title = paragraphs.find(p => /font-weight:\s*bold/i.test(p.getAttribute('style') || ''));
        if (!title || !title.textContent.trim()) continue;
        total += 1;
        if (items.length >= HIGHLIGHT_PER_SECTION || shown >= HIGHLIGHT_LIMIT) continue;
        const summary = paragraphs.find(p => p !== title && !p.querySelector('strong, a') &&
          !/font-size:\s*12px/i.test(p.getAttribute('style') || ''));
        const anchor = Array.from(block.querySelectorAll('a[href]')).find(a => safeSourceUrl(a.getAttribute('href')));
        const after = anchor?.nextSibling?.nodeType === Node.TEXT_NODE ? anchor.nextSibling.textContent : '';
        const time = (after.match(/^\s*·\s*([^\n·]+)/) || [])[1] || '';
        items.push({title: title.textContent.trim(), summary: summary?.textContent.trim() || '',
          source: anchor ? {name: anchor.textContent.trim(), url: safeSourceUrl(anchor.getAttribute('href')), time: time.trim()} : null});
        shown += 1;
      }
      if (items.length) sections.push({title: heading.textContent.trim(), items});
    }
    const result = {bilingual: Boolean(chinese), contentLang: chinese && root === chinese ? 'zh-CN' : 'en', sections, total, shown};
    highlightCache.clear();
    highlightCache.set(cacheKey, result);
    return result;
  }
  function highlightStory(item, tag, className) {
    const story = document.createElement(tag); story.className = className;
    const title = document.createElement(tag === 'article' ? 'h3' : 'p'); title.className = 'highlight-title'; title.textContent = item.title;
    story.append(title);
    if (item.summary) {
      const summary = document.createElement('p'); summary.className = 'highlight-summary'; summary.textContent = item.summary;
      story.append(summary);
    }
    if (item.source) {
      const source = document.createElement('p'); source.className = 'highlight-source';
      const link = document.createElement('a'); link.href = item.source.url; link.target = '_blank'; link.rel = 'noopener noreferrer';
      link.textContent = item.source.name || item.source.url;
      source.append(link);
      if (item.source.time) {
        const time = document.createElement('span'); time.className = 'highlight-time'; time.textContent = item.source.time;
        source.append(time);
      }
      story.append(source);
    }
    return story;
  }
  function renderHighlights(highlights) {
    const container = $('edition-highlights');
    const nodes = [];
    const [first, ...others] = highlights.sections;
    // The first item of the first section leads, front-page style.
    const lead = highlightStory(first.items[0], 'article', 'lead-story');
    const kicker = document.createElement('p'); kicker.className = 'lead-kicker';
    const label = document.createElement('span'); label.textContent = t('leadLabel');
    kicker.append(label, ' · ' + first.title);
    lead.prepend(kicker);
    nodes.push(lead);
    const columns = document.createElement('div'); columns.className = 'front-columns';
    for (const section of [{...first, items: first.items.slice(1)}, ...others]) {
      if (!section.items.length) continue;
      const block = document.createElement('section'); block.className = 'highlight-section';
      const heading = document.createElement('h3'); heading.className = 'highlight-section-title'; heading.textContent = section.title;
      const list = document.createElement('ol'); list.className = 'highlight-list';
      for (const item of section.items) list.append(highlightStory(item, 'li', 'highlight-item'));
      block.append(heading, list); columns.append(block);
    }
    if (columns.children.length) nodes.push(columns);
    if (highlights.total > highlights.shown) {
      const more = document.createElement('p'); more.className = 'highlight-more'; more.lang = document.documentElement.lang;
      more.textContent = t('highlightsMore', {count: highlights.total - highlights.shown});
      nodes.push(more);
    }
    container.lang = highlights.contentLang;
    container.replaceChildren(...nodes);
  }
  function fitFrame(frame) {
    try {
      const doc = frame.contentDocument;
      if (!doc?.documentElement || frame.hidden) return;
      frame.style.height = '0px';
      const borders = frame.offsetHeight - frame.clientHeight;
      frame.style.height = Math.ceil(doc.documentElement.scrollHeight + borders) + 'px';
      frame.classList.add('fitted');
    } catch { /* A frame that cannot be measured keeps its stylesheet height. */ }
  }
  let fitTimer = null;
  window.addEventListener('resize', () => {
    clearTimeout(fitTimer);
    fitTimer = setTimeout(() => document.querySelectorAll('iframe.digest-frame.fitted').forEach(fitFrame), 150);
  });
  function showPreview(frameId, preview) {
    const frame = $(frameId);
    frame.onload = () => fitFrame(frame);
    if (typeof preview?.html !== 'string' || !preview.html) return false;
    const parsed = new DOMParser().parseFromString(preview.html, 'text/html');
    const hasChinese = Boolean(parsed.querySelector('[data-digest-language="zh-CN"]'));
    const languageNote = frame.parentElement?.querySelector('.content-language-note');
    if (languageNote) {
      const label = hasChinese ? 'contentBilingualNotice' : 'contentLanguageNotice';
      languageNote.setAttribute('data-i18n', label);
      languageNote.textContent = t(label);
    }
    let coverage = hasChinese ? null : parsed.querySelector('[data-digest-block="coverage"]')?.closest('tr');
    if (!hasChinese && !coverage) {
      const heading = Array.from(parsed.querySelectorAll('td > strong')).find(node =>
        ['Coverage notice', '资料覆盖提醒'].includes(node.textContent.trim()));
      coverage = heading?.closest('tr');
    }
    const parent = coverage?.parentElement;
    if (parent?.tagName === 'TBODY') {
      const footer = Array.from(parent.children).find(row => row.tagName === 'TR' &&
        (row.matches('[data-digest-block="footer"]') || Array.from(row.children).some(cell =>
          cell.tagName === 'TD' && (cell.matches('[data-digest-block="footer"]') ||
            (cell.textContent.trim().startsWith('LevyQuant Daily ·') || cell.textContent.trim().startsWith('LévyQuant Daily ·') || cell.textContent.trim().startsWith('Lévy Quant Daily ·'))))));
      if (footer && footer !== coverage && footer.parentElement === parent) {
        if (coverage.nextElementSibling !== footer) parent.insertBefore(coverage, footer);
        for (const node of [coverage, ...Array.from(coverage.children).filter(cell => cell.tagName === 'TD')]) {
          node.style.fontSize = '11px';
          node.style.color = '#70757a';
          node.style.backgroundColor = 'transparent';
          node.style.borderLeft = '0';
        }
      }
    }
    frame.srcdoc = '<!doctype html>\n' + parsed.documentElement.outerHTML;
    frame.hidden = false;
    return true;
  }
  function validArchiveMonth(value) {
    return typeof value === 'string' && /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(value) && !value.startsWith('0000');
  }
  function validArchiveDate(value) {
    if (typeof value !== 'string' || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value) || value.startsWith('0000')) return false;
    try { return new Date(value + 'T00:00:00Z').toISOString().slice(0, 10) === value; } catch { return false; }
  }
  function archiveMonths(values) {
    if (!Array.isArray(values) || values.some(value => !validArchiveMonth(value))) throw errorFor('archiveIndexUnavailable');
    return [...new Set(values)].sort().reverse();
  }
  function archiveMonthLabel(value) {
    return new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-US',
      {year: 'numeric', month: 'long', timeZone: 'UTC'}).format(new Date(value + '-01T00:00:00Z'));
  }
  function archiveDateLabel(value) {
    return new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-US',
      {year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC'}).format(new Date(value + 'T00:00:00Z'));
  }
  function renderArchive() {
    if (!$('archive-month')) return;
    const state = archiveState;
    const month = $('archive-month'); month.replaceChildren();
    for (const value of state.months) {
      const option = document.createElement('option'); option.value = value; option.textContent = archiveMonthLabel(value); month.append(option);
    }
    if (!state.months.length) {
      const option = document.createElement('option'); option.value = '';
      option.textContent = t(state.indexLoading ? 'archiveLoadingMonths' : state.indexError ? 'archiveMonthsUnavailable' : 'archiveNoMonths');
      month.append(option);
    }
    month.value = state.month; month.disabled = state.indexLoading || !state.months.length;
    if ($('archive-query').value !== state.query) $('archive-query').value = state.query;
    if ($('archive-date').value !== state.date) $('archive-date').value = state.date;
    $('archive-search-button').disabled = state.indexLoading || state.searching || !state.month;
    $('archive-date-button').disabled = state.opening || !validArchiveDate(state.date);
    $('archive-retry').hidden = !state.indexError || state.indexLoading;
    message('archive-index-status', state.indexLoading ? 'archiveLoadingMonths' : state.indexError || (!state.months.length ? 'archiveEmpty' : ''), !!state.indexError);
    const results = state.results, list = $('archive-results-list'); list.replaceChildren();
    list.setAttribute('aria-busy', String(state.searching));
    if (results) {
      for (const item of results.items) {
        const row = document.createElement('li'); row.className = 'archive-item';
        const link = document.createElement('a'); link.className = 'archive-result-link';
        link.href = '/archive?date=' + encodeURIComponent(item.date);
        if (state.selected?.date === item.date) link.setAttribute('aria-current', 'date');
        const date = document.createElement('time'); date.className = 'archive-result-date'; date.dateTime = item.date; date.textContent = archiveDateLabel(item.date);
        const subject = document.createElement('span'); subject.className = 'archive-subject'; subject.textContent = item.subject;
        link.append(date, subject);
        link.addEventListener('click', event => {
          if (event.button > 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault(); openArchiveEdition(item.date);
        });
        const excerpt = document.createElement('p'); excerpt.className = 'archive-excerpt'; excerpt.textContent = item.excerpt || t('archiveNoExcerpt');
        row.append(link, excerpt); list.append(row);
      }
    }
    const count = results?.items.length || 0;
    const values = results ? {first: count ? (results.page - 1) * 10 + 1 : 0,
      last: count ? (results.page - 1) * 10 + count : 0, total: results.total, month: archiveMonthLabel(results.month)} : {};
    message('archive-results-status', state.searching ? 'archiveLoadingResults' : state.searchError ||
      (results ? count ? 'archiveResultCount' : 'archiveNoResults' : state.indexLoading || !state.months.length ? '' : 'archiveReadyPrompt'), !!state.searchError, values);
    $('archive-prev').disabled = state.searching || !results || results.page <= 1;
    $('archive-next').disabled = state.searching || !results || !results.has_more;
    $('archive-page').textContent = results ? t('archivePage', {page: results.page}) : '';
    $('archive-reader-panel').hidden = !state.selected && !state.opening;
    $('archive-reader-heading').textContent = state.selected?.subject || (state.opening ? t('archiveOpening') : '');
    $('archive-reader-date').textContent = state.selected ? archiveDateLabel(state.selected.date) : '';
    $('archive-share-link').hidden = !state.selected;
    if (state.selected) $('archive-share-link').href = '/archive?date=' + encodeURIComponent(state.selected.date);
    message('archive-open-status', state.opening ? 'archiveOpening' : state.openError, !!state.openError);
  }
  function archiveFiltersChanged() {
    archiveSearchSequence += 1;
    archiveSearchController?.abort(); archiveSearchController = null;
    archiveState.searching = false; archiveState.searchError = ''; archiveState.results = null;
    renderArchive();
  }
  function archiveSearchResult(data, requestedMonth, query, page) {
    const months = archiveMonths(data.months), month = requestedMonth || months[0] || '';
    if (data.month !== month || data.page !== page || data.page_size !== 10 || !Number.isSafeInteger(data.total) || data.total < 0 ||
        typeof data.has_more !== 'boolean' || !Array.isArray(data.items) || data.items.length > 10 || data.items.some(item =>
          !item || !validArchiveDate(item.date) || item.date.slice(0, 7) !== month || typeof item.subject !== 'string' || typeof item.excerpt !== 'string') ||
        (!month && (data.total !== 0 || data.items.length || data.has_more))) throw errorFor('archiveSearchUnavailable');
    return {months, month, query, page, total: data.total, has_more: data.has_more, items: data.items.map(item =>
      ({date: item.date, subject: item.subject, excerpt: item.excerpt}))};
  }
  async function loadArchiveIndex(preferredDate = '') {
    const sequence = ++archiveIndexSequence;
    const searchSequence = ++archiveSearchSequence, query = archiveState.query.trim();
    archiveSearchController?.abort(); archiveSearchController = null;
    let month = validArchiveDate(preferredDate) ? preferredDate.slice(0, 7) : archiveState.month;
    archiveState.indexLoading = true; archiveState.indexError = ''; archiveState.searching = true;
    archiveState.searchError = ''; archiveState.results = null; renderArchive();
    try {
      let data = await api('/api/archive/search', {method: 'POST', body: {month, query, page: 1}});
      if (sequence !== archiveIndexSequence) return;
      let result = archiveSearchResult(data, month, query, 1);
      if (month && !result.months.includes(month)) {
        month = result.months[0] || '';
        if (month) {
          data = await api('/api/archive/search', {method: 'POST', body: {month, query, page: 1}});
          if (sequence !== archiveIndexSequence) return;
          result = archiveSearchResult(data, month, query, 1);
          if (!result.months.includes(month)) throw errorFor('archiveSearchUnavailable');
        } else if (result.total || result.items.length || result.has_more) throw errorFor('archiveSearchUnavailable');
      }
      archiveState.months = result.months; archiveState.month = month || result.months[0] || '';
      archiveState.results = archiveState.month && searchSequence === archiveSearchSequence ? result : null;
    } catch (error) {
      if (sequence !== archiveIndexSequence) return;
      archiveState.indexError = error.status === 429 ? 'msgRateLimited' : 'archiveIndexUnavailable';
    } finally {
      if (sequence === archiveIndexSequence) {
        archiveState.indexLoading = false;
        if (searchSequence === archiveSearchSequence) archiveState.searching = false;
        renderArchive();
      }
    }
  }
  async function searchArchive(page = 1) {
    if (archiveState.indexLoading) return;
    const month = archiveState.month, query = archiveState.query.trim();
    if (!validArchiveMonth(month)) { archiveState.searchError = 'archiveMonthRequired'; renderArchive(); return; }
    if (query.length > 100 || /[\x00-\x1f\x7f]/.test(query)) { archiveState.searchError = 'archiveQueryInvalid'; renderArchive(); return; }
    const sequence = ++archiveSearchSequence;
    archiveSearchController?.abort(); archiveSearchController = new AbortController();
    archiveState.query = query; archiveState.searching = true; archiveState.searchError = ''; archiveState.results = null; renderArchive();
    try {
      const data = await api('/api/archive/search', {method: 'POST', signal: archiveSearchController.signal, body: {month, query, page}});
      if (sequence !== archiveSearchSequence) return;
      archiveState.results = archiveSearchResult(data, month, query, page);
    } catch (error) {
      if (sequence !== archiveSearchSequence || error.name === 'AbortError') return;
      archiveState.searchError = error.status === 429 ? 'msgRateLimited' : 'archiveSearchUnavailable';
    } finally {
      if (sequence === archiveSearchSequence) { archiveState.searching = false; renderArchive(); }
    }
  }
  async function openArchiveEdition(date, scroll = true) {
    if (!validArchiveDate(date)) { archiveState.openError = 'archiveDateInvalid'; renderArchive(); return; }
    const sequence = ++archiveOpenSequence;
    archiveOpenController?.abort(); archiveOpenController = new AbortController();
    archiveState.date = date; archiveState.opening = true; archiveState.openError = ''; archiveState.selected = null;
    $('archive-preview').srcdoc = ''; $('archive-preview').hidden = true; renderArchive();
    try {
      const data = await api('/api/archive/edition', {method: 'POST', signal: archiveOpenController.signal, body: {date}});
      if (sequence !== archiveOpenSequence) return;
      const edition = data.edition;
      if (!edition || edition.date !== date || typeof edition.subject !== 'string' || typeof edition.text !== 'string' ||
          typeof edition.html !== 'string' || !showPreview('archive-preview', edition)) throw errorFor('archiveEditionUnavailable');
      archiveState.selected = {date, subject: edition.subject};
      history.replaceState(null, '', '/archive?date=' + encodeURIComponent(date));
      renderArchive();
      if (scroll) {
        $('archive-reader-heading').focus({preventScroll: true});
        $('archive-reader-panel').scrollIntoView({block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
      }
    } catch (error) {
      if (sequence !== archiveOpenSequence || error.name === 'AbortError') return;
      archiveState.openError = error.status === 404 ? 'archiveEditionNotFound' : error.status === 429 ? 'msgRateLimited' : 'archiveEditionUnavailable';
    } finally {
      if (sequence === archiveOpenSequence) { archiveState.opening = false; renderArchive(); }
    }
  }
  // --- Public key-dates calendar (/calendar), reading /api/calendar.json ---
  const calendarState = {data: null, status: 'loading', month: '', selected: '',
    query: '', from: '', to: '', category: 'all', importance: 'all'};
  function calendarFiltered() {
    const state = calendarState;
    return calendarEvents().filter(row => (state.category === 'all' || row.category === state.category) &&
      (state.importance === 'all' || row.importance <= Number(state.importance)));
  }
  function calendarSearchActive() {
    const s = calendarState;
    return !!(s.query.trim() || s.from || s.to || s.category !== 'all' || s.importance !== 'all');
  }
  function calendarMatches() {
    const s = calendarState;
    const needle = s.query.trim().toLowerCase();
    return calendarFiltered().filter(row => {
      if (s.from && row.date < s.from) return false;
      if (s.to && row.date > s.to) return false;
      if (!needle) return true;
      const haystack = [row.title_en, row.title_zh, (row.tickers || []).join(' '), row.note_en, row.note_zh,
        TEXT.en['keyCategory_' + row.category], TEXT.zh['keyCategory_' + row.category],
        TEXT.en['calShort_' + row.category], TEXT.zh['calShort_' + row.category], row.source_name]
        .filter(value => typeof value === 'string').join(' ').toLowerCase();
      return needle.split(/\s+/).every(part => haystack.includes(part));
    }).sort((a, b) => a.date.localeCompare(b.date) || a.importance - b.importance);
  }
  function renderCalendarResults() {
    const panel = $('calendar-results');
    if (!panel) return;
    panel.hidden = !calendarSearchActive() || calendarState.status !== 'ready';
    if (panel.hidden) return;
    const matches = calendarMatches();
    const byDate = new Map();
    for (const row of matches) { if (!byDate.has(row.date)) byDate.set(row.date, []); byDate.get(row.date).push(row); }
    $('calendar-results-heading').textContent = byDate.size ? t('calendarResults', {count: byDate.size}) : t('calendarNoResults');
    $('calendar-results-list').replaceChildren(...[...byDate.entries()].slice(0, 120).map(([day, rows]) => {
      const li = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'calendar-result';
      const when = document.createElement('span'); when.className = 'calendar-result-date'; when.textContent = calendarDayLabel(day);
      const what = document.createElement('span'); what.className = 'calendar-result-events';
      for (const row of rows) {
        const chip = document.createElement('span'); chip.className = 'cal-chip cal-i' + row.importance;
        chip.textContent = keyDateTitle(row); what.append(chip);
      }
      button.append(when, what);
      button.addEventListener('click', () => {
        calendarState.month = day.slice(0, 7); calendarState.selected = day; renderCalendar();
        $('calendar-day-heading').focus();
      });
      li.append(button);
      return li;
    }));
  }
  function newYorkToday() {
    return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York'}).format(new Date());
  }
  function calendarShortLabel(row) {
    const tickers = Array.isArray(row.tickers) ? row.tickers : [];
    if (row.category === 'sec_filing') {
      const form = /10-K/.test(row.title_en || '') ? '10-K' : '10-Q';
      return tickers.length ? tickers[0] + ' ' + form : form;
    }
    if (row.category === 'earnings' && tickers.length) return tickers[0] + ' ' + t('calShort_earnings');
    if (TEXT.en['calShort_' + row.category] && row.category !== 'earnings') return t('calShort_' + row.category);
    const title = keyDateTitle(row);
    return Array.from(title).length > 14 ? Array.from(title).slice(0, 13).join('') + '…' : title;
  }
  function calendarMonthLabel(month) {
    const [year, number] = month.split('-').map(Number);
    return new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-US', {year: 'numeric', month: 'long', timeZone: 'UTC'})
      .format(new Date(Date.UTC(year, number - 1, 1)));
  }
  function calendarDayLabel(day) {
    const [year, month, date] = day.split('-').map(Number);
    return new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-US', {weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC'})
      .format(new Date(Date.UTC(year, month - 1, date)));
  }
  function shiftMonth(month, delta) {
    const [year, number] = month.split('-').map(Number);
    const moved = new Date(Date.UTC(year, number - 1 + delta, 1));
    return moved.getUTCFullYear() + '-' + String(moved.getUTCMonth() + 1).padStart(2, '0');
  }
  function calendarEvents() {
    const events = calendarState.data && Array.isArray(calendarState.data.events) ? calendarState.data.events : [];
    return events.filter(row => row && /^\d{4}-\d{2}-\d{2}$/.test(row.date || '') && [1, 2, 3].includes(row.importance));
  }
  function renderCalendar() {
    if (!$('calendar-body') || !/^\d{4}-\d{2}$/.test(calendarState.month)) return;
    const state = calendarState;
    const status = $('calendar-status');
    status.textContent = state.status === 'loading' ? t('calendarLoading') : state.status === 'unavailable' ? t('calendarUnavailable') :
      (state.data && Array.isArray(state.data.gaps) && state.data.gaps.length ? t('calendarGaps', {names: state.data.gaps.join(language === 'zh' ? '、' : ', ')}) : '');
    status.classList.toggle('error', state.status === 'unavailable');
    $('calendar-month-label').textContent = calendarMonthLabel(state.month);
    const weekdayNames = language === 'zh' ? ['一', '二', '三', '四', '五', '六', '日'] : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    $('calendar-weekdays').replaceChildren(...weekdayNames.map(name => {
      const th = document.createElement('th'); th.scope = 'col'; th.textContent = name; return th;
    }));
    const notes = state.data && state.data.month_notes && state.data.month_notes.notes || {};
    const note = (notes[state.month] || {})[language === 'zh' ? 'zh' : 'en'] || '';
    $('calendar-month-note').hidden = !note;
    $('calendar-month-note-text').textContent = note;
    const category = $('calendar-category');
    if (category) {
      const options = [['all', t('calendarAllCategories')], ...KEY_DATE_CATEGORIES.map(key => [key, t('keyCategory_' + key)])];
      category.replaceChildren(...options.map(([value, label]) => new Option(label, value)));
      category.value = state.category;
    }
    const byDay = new Map();
    for (const row of calendarFiltered()) {
      if (!row.date.startsWith(state.month + '-')) continue;
      if (!byDay.has(row.date)) byDay.set(row.date, []);
      byDay.get(row.date).push(row);
    }
    const [year, month] = state.month.split('-').map(Number);
    const first = new Date(Date.UTC(year, month - 1, 1));
    const days = new Date(Date.UTC(year, month, 0)).getUTCDate();
    const lead = (first.getUTCDay() + 6) % 7; // Monday first
    const today = newYorkToday();
    const rows = [];
    let cells = [];
    const pushRow = () => { const tr = document.createElement('tr'); tr.append(...cells); rows.push(tr); cells = []; };
    for (let index = 0; index < lead; index++) { const td = document.createElement('td'); td.className = 'cal-empty'; cells.push(td); }
    for (let date = 1; date <= days; date++) {
      const day = state.month + '-' + String(date).padStart(2, '0');
      const td = document.createElement('td');
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'cal-day' + (day === today ? ' cal-today' : '') + (day === state.selected ? ' cal-selected' : '');
      button.setAttribute('aria-pressed', String(day === state.selected));
      const events = (byDay.get(day) || []).sort((a, b) => a.importance - b.importance || (a.time || '99:99').localeCompare(b.time || '99:99'));
      button.setAttribute('aria-label', calendarDayLabel(day) + (events.length ? ' · ' + t('calendarDayEvents', {count: events.length}) : ''));
      const number = document.createElement('span');
      number.className = 'cal-number'; number.textContent = String(date);
      button.append(number);
      for (const row of events) {
        const chip = document.createElement('span');
        chip.className = 'cal-chip cal-i' + row.importance;
        chip.textContent = calendarShortLabel(row);
        button.append(chip);
      }
      button.addEventListener('click', () => { state.selected = day; renderCalendar(); $('calendar-day-heading').focus({preventScroll: false}); });
      td.append(button);
      if ((lead + date - 1) % 7 >= 5) td.className = 'cal-weekend';
      cells.push(td);
      if (cells.length === 7) pushRow();
    }
    if (cells.length) { while (cells.length < 7) { const td = document.createElement('td'); td.className = 'cal-empty'; cells.push(td); } pushRow(); }
    $('calendar-body').replaceChildren(...rows);
    renderCalendarDay();
    renderCalendarResults();
  }
  function renderCalendarDay() {
    const state = calendarState;
    $('calendar-day-heading').textContent = state.selected ? calendarDayLabel(state.selected) : '';
    const list = $('calendar-day-list');
    const editorial = state.data && state.data.editorial && state.data.editorial.by_category || {};
    const events = calendarFiltered().filter(row => row.date === state.selected)
      .sort((a, b) => a.importance - b.importance || (a.time || '99:99').localeCompare(b.time || '99:99'));
    if (!events.length) {
      const li = document.createElement('li'); li.className = 'muted';
      li.textContent = state.status === 'ready' ? t('calendarNoEvents') : '';
      list.replaceChildren(li);
      return;
    }
    list.replaceChildren(...events.map(row => {
      const li = document.createElement('li');
      li.className = 'cal-event cal-event-i' + row.importance;
      const head = document.createElement('p');
      head.className = 'cal-event-head';
      const time = document.createElement('span');
      time.className = 'cal-event-time';
      time.textContent = row.time ? row.time + ' ' + t('calendarEt') : t('calendarTimeUnknown');
      const title = document.createElement('strong');
      title.textContent = keyDateTitle(row);
      head.append(time, ' ', title);
      const meta = document.createElement('p');
      meta.className = 'small muted';
      meta.textContent = [t('keyCategory_' + row.category), t('keyDatesImportance' + row.importance),
        row.status === 'tentative' ? t('calendarTentative') : '', row.origin === 'manual' ? t('calendarManual') : ''].filter(Boolean).join(' · ');
      li.append(head, meta);
      const why = (editorial[row.category] || {})[language === 'zh' ? 'why_zh' : 'why_en'];
      if (why && row.importance === 1) {
        const p = document.createElement('p'); p.className = 'small';
        p.textContent = t('calendarWhy') + (language === 'zh' ? '：' : ': ') + why;
        li.append(p);
      }
      const note = language === 'zh' ? row.note_zh : row.note_en;
      if (note) {
        const p = document.createElement('p'); p.className = 'small cal-event-note';
        p.textContent = t('calendarNote') + (language === 'zh' ? '：' : ': ') + note;
        li.append(p);
      }
      if (typeof row.source_url === 'string' && /^https:\/\//.test(row.source_url)) {
        const a = document.createElement('a');
        a.className = 'text-link small'; a.href = row.source_url; a.target = '_blank'; a.rel = 'noopener noreferrer';
        a.textContent = t('calendarSource') + (language === 'zh' ? '：' : ': ') + (row.source_name || row.source_url);
        li.append(a);
      }
      return li;
    }));
  }
  async function calendarPage() {
    const today = newYorkToday();
    calendarState.month = today.slice(0, 7);
    calendarState.selected = today;
    $('calendar-prev').addEventListener('click', () => { calendarState.month = shiftMonth(calendarState.month, -1); renderCalendar(); });
    $('calendar-next').addEventListener('click', () => { calendarState.month = shiftMonth(calendarState.month, 1); renderCalendar(); });
    $('calendar-today').addEventListener('click', () => { calendarState.month = today.slice(0, 7); calendarState.selected = today; renderCalendar(); });
    $('calendar-jump').addEventListener('change', event => {
      const value = event.target.value;
      if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return;
      calendarState.month = value.slice(0, 7); calendarState.selected = value; renderCalendar();
      $('calendar-day-heading').focus();
    });
    $('calendar-search').addEventListener('submit', event => event.preventDefault());
    $('calendar-query').addEventListener('input', event => { calendarState.query = event.target.value.slice(0, 80); renderCalendarResults(); });
    for (const [id, key] of [['calendar-from', 'from'], ['calendar-to', 'to']]) {
      $(id).addEventListener('change', event => {
        calendarState[key] = /^\d{4}-\d{2}-\d{2}$/.test(event.target.value) ? event.target.value : ''; renderCalendarResults();
      });
    }
    $('calendar-category').addEventListener('change', event => { calendarState.category = event.target.value || 'all'; renderCalendar(); });
    $('calendar-importance').addEventListener('change', event => { calendarState.importance = event.target.value || 'all'; renderCalendar(); });
    $('calendar-clear').addEventListener('click', () => {
      Object.assign(calendarState, {query: '', from: '', to: '', category: 'all', importance: 'all'});
      for (const id of ['calendar-query', 'calendar-from', 'calendar-to', 'calendar-jump']) $(id).value = '';
      $('calendar-importance').value = 'all';
      renderCalendar();
    });
    renderCalendar();
    try {
      const data = await api('/api/calendar.json');
      if (!data || data.schema !== 'levyquant-calendar/1' || !Array.isArray(data.events)) throw errorFor('calendarUnavailable');
      calendarState.data = data;
      calendarState.status = 'ready';
    } catch {
      calendarState.status = 'unavailable';
    }
    renderCalendar();
  }
  function archivePage() {
    $('archive-query').addEventListener('input', () => { archiveState.query = $('archive-query').value; archiveFiltersChanged(); });
    $('archive-month').addEventListener('change', () => { archiveState.month = $('archive-month').value; archiveFiltersChanged(); });
    $('archive-date').addEventListener('input', () => { archiveState.date = $('archive-date').value; renderArchive(); });
    $('archive-search-form').addEventListener('submit', event => { event.preventDefault(); searchArchive(1); });
    $('archive-date-form').addEventListener('submit', event => { event.preventDefault(); openArchiveEdition($('archive-date').value); });
    $('archive-prev').addEventListener('click', () => { if (!archiveState.searching && archiveState.results?.page > 1) searchArchive(archiveState.results.page - 1); });
    $('archive-next').addEventListener('click', () => { if (!archiveState.searching && archiveState.results?.has_more) searchArchive(archiveState.results.page + 1); });
    $('archive-retry').addEventListener('click', () => loadArchiveIndex());
    const shared = new URLSearchParams(location.search).get('date') || '';
    loadArchiveIndex(validArchiveDate(shared) ? shared : '').then(() => {
      // Without a shared date, open the newest edition so the reader is never empty.
      if (shared || archiveState.selected || archiveState.opening) return;
      const latest = (archiveState.results?.items || []).map(item => item.date).sort().pop();
      if (latest) openArchiveEdition(latest, false);
    });
    if (shared) {
      if (validArchiveDate(shared)) openArchiveEdition(shared, false);
      else { archiveState.openError = 'archiveDateInvalid'; renderArchive(); }
    }
  }
  async function publicPage() {
    const path = location.pathname.replace(/\/$/, '');
    if (path === '/confirm' || path === '/unsubscribe') {
      $('landing').hidden = true;
      $('subscription-flow').hidden = false;
      const params = new URLSearchParams(location.search);
      view.flow = {unsubscribe: path === '/unsubscribe', id: params.get('id') || '', token: params.get('token') || '', busy: false, completed: false};
      history.replaceState(null, '', path);
      renderFlow();
      if (!view.flow.id || !view.flow.token) {
        message('flow-status', 'flowInvalidLink', true);
        return;
      }
      $('flow-button').addEventListener('click', async () => {
        const flow = view.flow;
        if (flow.busy || flow.completed) return;
        flow.busy = true;
        renderFlow();
        try {
          const result = await api(flow.unsubscribe ? '/api/unsubscribe' : '/api/confirm', {method: 'POST', body: {id: flow.id, token: flow.token}});
          const ok = ['confirmed', 'unsubscribed'].includes(result.status);
          flow.completed = true;
          message('flow-status', ok ? (flow.unsubscribe ? 'flowUnsubscribed' : 'flowConfirmed') : 'flowExpired', !ok);
        } catch {
          message('flow-status', 'flowFailed', true);
        } finally {
          flow.busy = false;
          renderFlow();
        }
      });
      return;
    }
    try {
      const data = await api('/api/public/preview');
      view.signupEnabled = data.signup_enabled === true;
      if (data.available && typeof data.html === 'string' && data.html) {
        const highlights = editionHighlights(data.html, language);
        // The full frame remains the fallback when no item structure is recognised.
        if (highlights.shown || showPreview('public-preview', data)) {
          view.edition = {subject: data.subject, date: data.date, html: highlights.shown ? data.html : ''};
          $('preview-empty').hidden = true;
        }
      }
    } catch { /* The landing page remains usable while the service starts. */ }
    renderPublicState();
    $('signup-form').addEventListener('submit', async event => {
      event.preventDefault();
      if (!view.signupEnabled || view.signupSubmitting || !$('signup-form').reportValidity()) return;
      view.signupSubmitting = true;
      renderPublicState();
      message('signup-status', 'signupSubmitting');
      try {
        await api('/api/subscribe', {method: 'POST', body: {email: $('email').value.trim(), website: $('website').value}});
        message('signup-status', 'signupCheckEmail');
        $('signup-form').reset();
      } catch {
        message('signup-status', 'signupFailed', true);
      } finally {
        view.signupSubmitting = false;
        renderPublicState();
      }
    });
  }
  function emptyEmailLogin() {
    return {email: '', code: '', challengeId: null, requestBusy: false, verifyBusy: false, cooldownUntil: 0};
  }
  function resetEmailLogin() {
    emailLoginSequence += 1;
    if (emailLoginTimer) clearTimeout(emailLoginTimer);
    emailLoginTimer = null;
    emailLogin.email = ''; emailLogin.code = ''; emailLogin.challengeId = null;
    emailLogin = emptyEmailLogin();
    message('admin-email-login-status', '');
    renderEmailLogin();
  }
  function renderEmailLogin() {
    if (!$('admin-email-login-form')) return;
    const busy = emailLogin.requestBusy || emailLogin.verifyBusy || recoveryLoginBusy || logoutBusy || adminSessionRestoring;
    const seconds = Math.max(0, Math.ceil((emailLogin.cooldownUntil - Date.now()) / 1000));
    const email = $('admin-login-email');
    const code = $('admin-login-code');
    if (email.value !== emailLogin.email) email.value = emailLogin.email;
    if (code.value !== emailLogin.code) code.value = emailLogin.code;
    email.disabled = busy;
    // Show the code box as soon as a request starts so the page reacts at once;
    // typing is allowed while the request finishes, Verify waits for the challenge.
    code.disabled = busy && !(emailLogin.requestBusy && !emailLogin.verifyBusy && !recoveryLoginBusy
      && !logoutBusy && !adminSessionRestoring);
    $('admin-code-login-form').hidden = !emailLogin.challengeId && !emailLogin.requestBusy;
    $('admin-email-login-form').setAttribute('aria-busy', String(emailLogin.requestBusy));
    $('admin-code-login-form').setAttribute('aria-busy', String(emailLogin.verifyBusy));
    $('admin-request-code-button').disabled = busy || seconds > 0;
    $('admin-request-code-button').textContent = t(emailLogin.requestBusy ? 'adminRequestingCode' :
      seconds > 0 ? 'adminResendCountdown' : 'adminRequestCode', {seconds});
    $('admin-resend-code-button').disabled = busy || seconds > 0;
    $('admin-resend-code-button').textContent = t(seconds > 0 ? 'adminResendCountdown' : 'adminResendCode', {seconds});
    $('admin-verify-code-button').disabled = busy || !emailLogin.challengeId || !/^[0-9]{6}$/.test(emailLogin.code);
    $('admin-verify-code-button').textContent = t(emailLogin.verifyBusy ? 'adminVerifyingCode' : 'adminVerifyCode');
    $('admin-token').disabled = busy;
    $('admin-recovery-submit').disabled = busy;
    $('logout-button').disabled = logoutBusy;
    $('logout-button').textContent = t(logoutBusy ? 'adminSigningOut' : 'adminLogout');
  }
  function tickEmailLoginCooldown() {
    if (emailLoginTimer) clearTimeout(emailLoginTimer);
    emailLoginTimer = null;
    if (emailLogin.cooldownUntil > Date.now()) {
      emailLoginTimer = setTimeout(() => {
        renderEmailLogin();
        tickEmailLoginCooldown();
      }, 1000);
    }
  }
  async function requestAdminCode() {
    if (emailLogin.requestBusy || emailLogin.verifyBusy || recoveryLoginBusy || logoutBusy || adminSessionRestoring ||
      emailLogin.cooldownUntil > Date.now() || !$('admin-email-login-form').reportValidity()) return;
    const generation = ++adminGeneration;
    const sequence = ++emailLoginSequence;
    const state = emailLogin;
    state.email = $('admin-login-email').value.trim();
    state.code = ''; state.challengeId = null;
    state.requestBusy = true;
    state.cooldownUntil = Date.now() + 60000;
    renderEmailLogin(); tickEmailLoginCooldown();
    message('admin-email-login-status', 'adminRequestingCode');
    try {
      const result = await api('/api/admin-login/request', {method: 'POST', body: {email: state.email}});
      if (generation !== adminGeneration || sequence !== emailLoginSequence || state !== emailLogin) return;
      if (result?.status !== 'check_email' || typeof result.challenge_id !== 'string' ||
        !/^[A-Za-z0-9_-]{24}$/.test(result.challenge_id)) throw errorFor('adminEmailLoginUnavailable');
      state.challengeId = result.challenge_id;
      message('admin-email-login-status', 'adminCodeRequested');
    } catch (error) {
      if (generation !== adminGeneration || sequence !== emailLoginSequence || state !== emailLogin) return;
      message('admin-email-login-status', error.status === 429 ? 'msgRateLimited' : 'adminEmailLoginUnavailable', true);
    } finally {
      if (generation === adminGeneration && sequence === emailLoginSequence && state === emailLogin) {
        state.requestBusy = false;
        renderEmailLogin();
        if (state.challengeId) $('admin-login-code').focus();
      }
    }
  }
  function validAdminSession(result) {
    return result?.status === 'authenticated' && typeof result.expires_at === 'string' &&
      /(?:Z|[+-][0-9]{2}:[0-9]{2})$/.test(result.expires_at) &&
      Number.isFinite(Date.parse(result.expires_at));
  }
  function setAdminScreen(screen) {
    $('admin-shell').hidden = screen === 'login';
    $('admin-session-check').hidden = screen !== 'checking';
    $('admin-login').hidden = screen !== 'login';
    $('admin-dashboard').hidden = screen !== 'dashboard';
    $('logout-button').hidden = screen !== 'dashboard';
  }
  function showAdminDashboard(generation) {
    if (generation !== adminGeneration || !hasAdminSession()) return;
    $('admin-token').value = '';
    $('admin-recovery-login').open = false;
    setAdminScreen('dashboard');
    resetEmailLogin();
    message('login-status', '');
    refreshAdmin().catch(error => {
      if (!error.stale && generation === adminGeneration) showError('action-status', error);
    });
  }
  async function verifyAdminCode() {
    const code = $('admin-login-code').value;
    if (!emailLogin.challengeId || !/^[0-9]{6}$/.test(code) || emailLogin.requestBusy ||
      emailLogin.verifyBusy || recoveryLoginBusy || logoutBusy || adminSessionRestoring) return;
    const generation = ++adminGeneration;
    const sequence = ++emailLoginSequence;
    const state = emailLogin;
    state.code = code;
    state.verifyBusy = true;
    renderEmailLogin();
    message('admin-email-login-status', 'adminVerifyingCode');
    try {
      const result = await api('/api/admin-login/verify', {method: 'POST',
        body: {challenge_id: state.challengeId, code: state.code}});
      if (generation !== adminGeneration || sequence !== emailLoginSequence || state !== emailLogin) return;
      if (!validAdminSession(result)) throw errorFor('adminEmailLoginUnavailable');
      adminToken = '';
      adminCookieSession = true;
      state.code = ''; state.challengeId = null;
      showAdminDashboard(generation);
    } catch (error) {
      if (error.stale || generation !== adminGeneration || sequence !== emailLoginSequence || state !== emailLogin) return;
      adminToken = '';
      adminCookieSession = false;
      message('admin-email-login-status', error.status === 401 ? 'adminCodeInvalid' :
        error.status === 429 ? 'msgRateLimited' : 'adminEmailLoginUnavailable', true);
    } finally {
      if (generation === adminGeneration && sequence === emailLoginSequence && state === emailLogin) {
        state.verifyBusy = false;
        renderEmailLogin();
      }
    }
  }
  async function restoreAdminSession() {
    if (adminSessionRestoring) return;
    const generation = ++adminGeneration;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    adminSessionRestoring = true;
    setAdminScreen('checking');
    $('admin-session-retry').hidden = true;
    message('admin-session-status', 'adminRestoringSession');
    try {
      const result = await api('/api/admin/session', {signal: controller.signal});
      if (generation !== adminGeneration) return;
      if (!validAdminSession(result)) throw errorFor('adminSessionRestoreUnavailable');
      adminToken = '';
      adminCookieSession = true;
      showAdminDashboard(generation);
    } catch (error) {
      if (error.stale || generation !== adminGeneration) return;
      if (error.status === 401) {
        clearAdminSession();
      } else {
        message('admin-session-status', 'adminSessionRestoreUnavailable', true);
        $('admin-session-retry').hidden = false;
      }
    } finally {
      clearTimeout(timeout);
      if (generation === adminGeneration) {
        adminSessionRestoring = false;
        renderEmailLogin();
      }
    }
  }
  async function logout() {
    if (logoutBusy) return;
    if (!hasAdminSession()) { clearAdminSession(); return; }
    const generation = ++adminGeneration;
    logoutBusy = true;
    setAdminScreen('login');
    message('admin-email-login-status', 'adminSigningOut');
    renderEmailLogin();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    let signedOut = false;
    try {
      const result = await api('/api/admin/logout', {method: 'POST', admin: true, body: {}, signal: controller.signal});
      if (result?.status !== 'signed_out') throw errorFor('adminSignOutUnavailable');
      signedOut = true;
    } catch (error) {
      if (error.stale || generation !== adminGeneration) return;
      setAdminScreen('dashboard');
      message('action-status', 'adminSignOutUnavailable', true);
    }
    finally {
      clearTimeout(timeout);
      if (generation === adminGeneration) {
        if (signedOut) {
          clearAdminSession();
          message('admin-email-login-status', 'adminSignedOut');
        } else {
          logoutBusy = false;
          renderEmailLogin();
          renderSubscribers();
        }
      }
    }
  }
  function clearAdminSession() {
    adminGeneration += 1;
    adminToken = '';
    adminCookieSession = false;
    adminSessionRestoring = false;
    recoveryLoginBusy = false;
    logoutBusy = false;
    resetEmailLogin();
    if (previewTimer) clearTimeout(previewTimer);
    previewTimer = null;
    view.adminStatus = null;
    view.adminStatusUnavailable = false;
    view.subscribers = [];
    view.subscribersLoading = false;
    view.runs = [];
    view.subscribersUnavailable = false;
    view.runsUnavailable = false;
    deliveryLoadSequence += 1;
    view.deliveryReport = null;
    view.deliveryReportState = 'idle';
    pendingSubscriberActions.clear();
    subscriberLoadSequence += 1;
    subscriberRowDrafts.clear();
    subscriberAdd = emptySubscriberAdd();
    subscriberImport = emptySubscriberImport();
    subscriberExport = {busy: false, message: '', error: false};
    if ($('subscriber-import-file')) $('subscriber-import-file').value = '';
    renderSubscriberAdd();
    renderSubscriberImport();
    renderSubscriberExport();
    message('subscriber-management-status', '');
    moomooLoadSequence += 1;
    moomooSettings.draft = '';
    moomooSettings.savedQueries = [];
    moomooSettings.revision = null;
    moomooSettings = emptyMoomooSettings();
    renderMoomooSettings();
    keyDatesSequence += 1;
    keyDates = emptyKeyDates();
    resetKeyDateForm();
    renderKeyDates();
    picksSequence += 1;
    picks = emptyPicks();
    for (const id of ['pick-url', 'pick-title', 'pick-note-zh', 'pick-note-en']) if ($(id)) $(id).value = '';
    renderPicks();
    $('admin-token').value = '';
    setAdminScreen('login');
    $('admin-session-retry').hidden = true;
    message('admin-session-status', '');
    $('admin-status').textContent = '';
    $('subscriber-count').textContent = '';
    $('subscribers-body').replaceChildren();
    resetSubscriberFilters();
    renderDeliveryReport();
    $('private-preview').srcdoc = '';
    $('private-preview-panel').hidden = true;
    $('publish-button').disabled = true;
    message('login-status', '');
    message('action-status', '');
  }
  const CAPACITY_WARN_AT = 80;
  const CAPACITY_LIMIT = 100;
  function recipientEstimate() {
    if (!hasAdminSession()) return null;
    let estimate = null;
    if (Array.isArray(view.subscribers) && !view.subscribersLoading && !view.subscribersUnavailable) {
      estimate = view.subscribers.filter(item => item && item.status === 'confirmed').length;
    }
    const report = view.deliveryReportState === 'loaded' ? view.deliveryReport : null;
    if (report && Array.isArray(report.editions)) {
      for (const edition of report.editions) {
        const planned = edition && edition.recipient_count;
        if (Number.isInteger(planned) && planned >= 0) estimate = Math.max(estimate === null ? 0 : estimate, planned);
      }
    }
    return estimate;
  }
  function renderCapacityNotice() {
    const node = $('recipient-capacity-notice');
    if (!node) return;
    const count = recipientEstimate();
    if (count === null || count < CAPACITY_WARN_AT) {
      node.hidden = true;
      node.textContent = '';
      node.classList.remove('critical');
      return;
    }
    const critical = count >= CAPACITY_LIMIT;
    node.textContent = t(critical ? 'capacityCritical' : 'capacityWarning', {count, limit: CAPACITY_LIMIT});
    node.classList.toggle('critical', critical);
    node.hidden = false;
  }
  // Owner's choice (2026-11-29): new entries default to Confirmed with the consent
  // box already ticked; it stays visible and can be unticked before saving.
  function emptySubscriberAdd() {
    return {emails: '', status: 'confirmed', consent: true, busy: false, message: '', error: false, values: {}};
  }
  function emptySubscriberImport() {
    return {name: '', bytes: 0, csv: '', status: 'confirmed', consent: true, reading: false,
      readSequence: 0, busy: false, message: '', error: false, values: {}};
  }
  function subscriberImportBody(state) {
    return {action: 'import_csv', csv: state.csv, status: state.status,
      ...(state.status === 'confirmed' ? {consent: true} : {})};
  }
  function subscriberEncodedBytes(value) {
    return new TextEncoder().encode(JSON.stringify(value)).byteLength;
  }
  function parseSubscriberEmails(value) {
    const emails = value.trim().split(/[\s,;，；、]+/u).filter(Boolean);
    if (emails.length > 100) return {emails, error: 'subscriberTooMany'};
    const invalid = emails.some(email => {
      if (email.length > 254 || !/^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(email)) return true;
      const [local, domain] = email.split('@');
      return local.length > 64 || local.startsWith('.') || local.endsWith('.') || email.includes('..') ||
        domain.split('.').some(part => !part || part.length > 63 || part.startsWith('-') || part.endsWith('-'));
    });
    return {emails, error: invalid ? 'subscriberEmailsInvalid' : ''};
  }
  function subscriberMutationBusy() {
    return subscriberAdd.busy || subscriberImport.busy || subscriberImport.reading || pendingSubscriberActions.size > 0 || logoutBusy || adminSessionRestoring;
  }
  function subscriberLocked(item) {
    return item.status_locked === true || !['pending', 'confirmed', 'seeded'].includes(item.status) ||
      typeof item.id !== 'string' || !item.id;
  }
  function subscriberErrorKey(error) {
    if (error.subscriberCode === 'invalid_subscriber_csv') return 'subscriberCsvInvalid';
    if (error.subscriberCode === 'subscriber_capacity') return 'subscriberCapacity';
    if (error.status === 409) return 'subscriberConflict';
    if (error.status === 404) return 'subscriberNotFound';
    if (error.status === 400) return 'subscriberEmailsInvalid';
    if (error.status === 413) return 'subscriberBatchTooLarge';
    if (error.status === 429) return 'msgRateLimited';
    return 'subscriberSaveFailed';
  }
  function renderSubscriberAdd() {
    const field = $('subscriber-emails');
    if (!field) return;
    const state = subscriberAdd, parsed = parseSubscriberEmails(state.emails);
    const disabled = !hasAdminSession() || subscriberMutationBusy() || view.subscribersLoading || view.subscribersUnavailable;
    if (field.value !== state.emails) field.value = state.emails;
    field.disabled = disabled;
    field.setAttribute('aria-invalid', String(!!parsed.error));
    $('subscriber-add-status-choice').value = state.status;
    $('subscriber-add-status-choice').disabled = disabled;
    $('subscriber-add-consent-label').hidden = state.status !== 'confirmed';
    $('subscriber-add-consent').checked = state.consent;
    $('subscriber-add-consent').disabled = disabled;
    $('subscriber-add-form').setAttribute('aria-busy', String(state.busy));
    const missingConsent = state.status === 'confirmed' && !state.consent;
    $('subscriber-add-button').disabled = disabled || !parsed.emails.length || !!parsed.error || missingConsent;
    $('subscriber-add-button').textContent = t(state.busy ? 'subscriberAdding' : 'subscriberAddButton');
    message('subscriber-add-status', state.message || parsed.error ||
      (parsed.emails.length ? missingConsent ? 'subscriberConsentRequired' : 'subscriberReady' : ''),
      state.message ? state.error : !!parsed.error, state.message ? state.values : {count: parsed.emails.length});
  }
  function renderSubscriberImport() {
    const field = $('subscriber-import-file');
    if (!field) return;
    const state = subscriberImport;
    const disabled = !hasAdminSession() || subscriberMutationBusy() || view.subscribersLoading || view.subscribersUnavailable;
    const missingConsent = state.status === 'confirmed' && !state.consent;
    const oversized = !!state.csv && subscriberEncodedBytes(subscriberImportBody(state)) > 32768;
    field.disabled = disabled;
    field.setAttribute('aria-invalid', String(state.error && ['subscriberCsvInvalid', 'subscriberFileType',
      'subscriberFileEncoding', 'subscriberFileTooLarge', 'subscriberFileEmpty'].includes(state.message)));
    $('subscriber-import-status-choice').value = state.status;
    $('subscriber-import-status-choice').disabled = disabled;
    $('subscriber-import-consent-label').hidden = state.status !== 'confirmed';
    $('subscriber-import-consent').checked = state.consent;
    $('subscriber-import-consent').disabled = disabled;
    $('subscriber-import-form').setAttribute('aria-busy', String(state.busy || state.reading));
    $('subscriber-import-button').disabled = disabled || !state.csv || missingConsent || oversized;
    $('subscriber-import-button').textContent = t(state.busy ? 'subscriberImporting' : 'subscriberImportButton');
    $('subscriber-import-file-name').textContent = state.name ? t('subscriberFileSelected', {name: state.name, bytes: state.bytes}) : '';
    message('subscriber-import-status', state.reading ? 'subscriberFileReading' : state.message ||
      (oversized ? 'subscriberFileTooLarge' : state.csv ? missingConsent ? 'subscriberConsentRequired' : 'subscriberFileReady' : ''),
      state.error || oversized, state.values);
  }
  function renderSubscriberExport() {
    const button = $('subscriber-export-button');
    if (!button) return;
    button.disabled = !hasAdminSession() || subscriberMutationBusy() || subscriberExport.busy;
    button.textContent = t(subscriberExport.busy ? 'subscriberExporting' : 'subscriberExport');
    button.setAttribute('aria-busy', String(subscriberExport.busy));
    message('subscriber-export-status', subscriberExport.message, subscriberExport.error);
  }
  async function readSubscriberImportFile() {
    if (!hasAdminSession() || subscriberMutationBusy()) return;
    const state = subscriberImport, generation = adminGeneration, sequence = ++state.readSequence;
    const file = $('subscriber-import-file').files?.[0];
    Object.assign(state, {name: '', bytes: 0, csv: '', consent: state.status === 'confirmed', message: '', error: false, values: {}});
    if (!file) { renderSubscribers(); return; }
    state.name = file.name; state.bytes = file.size;
    if (!/\.(csv|txt)$/i.test(file.name)) { state.message = 'subscriberFileType'; state.error = true; renderSubscribers(); return; }
    if (!Number.isSafeInteger(file.size) || file.size > 28672) { state.message = 'subscriberFileTooLarge'; state.error = true; renderSubscribers(); return; }
    if (!file.size) { state.message = 'subscriberFileEmpty'; state.error = true; renderSubscribers(); return; }
    state.reading = true;
    renderSubscribers();
    try {
      const bytes = await file.arrayBuffer();
      if (generation !== adminGeneration || state !== subscriberImport || sequence !== state.readSequence) return;
      if (bytes.byteLength > 28672) throw errorFor('subscriberFileTooLarge');
      const csv = new TextDecoder('utf-8', {fatal: true}).decode(bytes);
      if (!csv.trim()) throw errorFor('subscriberFileEmpty');
      state.csv = csv;
      if (subscriberEncodedBytes(subscriberImportBody(state)) > 32768) { state.csv = ''; throw errorFor('subscriberFileTooLarge'); }
    } catch (error) {
      if (generation !== adminGeneration || state !== subscriberImport || sequence !== state.readSequence) return;
      state.message = ['subscriberFileTooLarge', 'subscriberFileEmpty'].includes(error.i18nKey) ? error.i18nKey : 'subscriberFileEncoding';
      state.error = true;
    } finally {
      if (state === subscriberImport && sequence === state.readSequence) {
        state.reading = false;
        if (generation !== adminGeneration && hasAdminSession()) {
          state.csv = ''; state.message = 'subscriberChooseFile'; state.error = true;
          $('subscriber-import-file').value = '';
        }
        renderSubscribers();
      }
    }
  }
  async function importSubscribers() {
    const state = subscriberImport;
    if (!hasAdminSession() || subscriberMutationBusy() || view.subscribersLoading || view.subscribersUnavailable) return;
    const body = subscriberImportBody(state);
    if (!state.csv || !['pending', 'confirmed'].includes(state.status) || subscriberEncodedBytes(body) > 32768) {
      state.message = state.csv ? 'subscriberFileTooLarge' : 'subscriberChooseFile'; state.error = true;
      renderSubscriberImport(); $('subscriber-import-file').focus(); return;
    }
    if (state.status === 'confirmed' && !state.consent) {
      state.message = 'subscriberConsentRequired'; state.error = true;
      renderSubscriberImport(); $('subscriber-import-consent').focus(); return;
    }
    await commitSubscriberAdd(state, body, () => {
      state.csv = ''; state.name = ''; state.bytes = 0; state.consent = state.status === 'confirmed';
      $('subscriber-import-file').value = '';
    });
  }
  async function exportSubscribers() {
    const state = subscriberExport, generation = adminGeneration;
    if (!hasAdminSession() || subscriberMutationBusy() || state.busy) return;
    state.busy = true; state.message = ''; state.error = false; renderSubscriberExport();
    try {
      const result = await api('/api/admin/subscribers/export', {admin: true});
      if (generation !== adminGeneration || state !== subscriberExport) return;
      if (typeof result?.csv !== 'string' || !result.csv || new TextEncoder().encode(result.csv).byteLength > 131072) throw errorFor('subscriberExportFailed');
      const url = URL.createObjectURL(new Blob([result.csv], {type: 'text/csv;charset=utf-8'}));
      const link = document.createElement('a');
      link.href = url; link.download = 'levyquant-subscribers.csv'; link.rel = 'noopener'; link.hidden = true;
      try { document.body.append(link); link.click(); }
      finally { link.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
      state.message = 'subscriberExported';
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== subscriberExport) return;
      state.message = error.status === 429 ? 'msgRateLimited' : 'subscriberExportFailed'; state.error = true;
    } finally {
      if (state === subscriberExport) { state.busy = false; renderSubscriberExport(); }
    }
  }
  async function reloadSubscriberList() {
    if (!hasAdminSession()) return false;
    view.subscribersLoading = true;
    renderSubscribers();
    try { return await loadAdminSubscribers(adminGeneration) === true; }
    catch { return false; }
  }
  async function addSubscribers() {
    const state = subscriberAdd, parsed = parseSubscriberEmails(state.emails);
    if (!hasAdminSession() || subscriberMutationBusy() || view.subscribersLoading || view.subscribersUnavailable) return;
    if (!parsed.emails.length || parsed.error || !['pending', 'confirmed'].includes(state.status)) {
      state.message = parsed.error || 'subscriberEmailsInvalid'; state.error = true;
      renderSubscriberAdd(); $('subscriber-emails').focus(); return;
    }
    if (state.status === 'confirmed' && !state.consent) {
      state.message = 'subscriberConsentRequired'; state.error = true;
      renderSubscriberAdd(); $('subscriber-add-consent').focus(); return;
    }
    await commitSubscriberAdd(state, {action: 'add', emails: parsed.emails, status: state.status,
      ...(state.status === 'confirmed' ? {consent: true} : {})}, () => { state.emails = ''; state.consent = state.status === 'confirmed'; });
  }
  async function commitSubscriberAdd(state, body, clearInput) {
    const generation = adminGeneration;
    const currentState = () => state === subscriberAdd || state === subscriberImport;
    state.busy = true; state.message = ''; state.error = false; subscriberLoadSequence += 1;
    renderSubscribers();
    try {
      const result = await api('/api/admin/subscribers', {method: 'POST', admin: true, body});
      if (generation !== adminGeneration || !currentState()) return;
      if (!result || !['added', 'skipped'].every(key => Number.isInteger(result[key]) && result[key] >= 0 && result[key] <= 100)) throw errorFor('subscriberSaveFailed');
      clearInput();
      state.values = {added: result.added, skipped: result.skipped}; state.message = 'subscriberAdded';
      subscriberLoadSequence += 1;
      const refreshed = await reloadSubscriberList();
      if (generation !== adminGeneration || !currentState()) return;
      if (!refreshed) state.message = 'subscriberAddRefreshFailed';
    } catch (error) {
      if (error.stale || generation !== adminGeneration || !currentState()) return;
      state.message = subscriberErrorKey(error); state.error = true;
    } finally {
      if (currentState()) {
        state.busy = false;
        if (generation !== adminGeneration && hasAdminSession()) { state.message = 'subscriberSaveFailed'; state.error = true; }
        renderSubscribers();
      }
    }
  }
  async function saveSubscriberStatus(item, draft, rowId, action = 'update_status') {
    const unsubscribe = action === 'suppress';
    const target = unsubscribe ? 'suppressed' : draft.value;
    if (!hasAdminSession() || subscriberMutationBusy() || view.subscribersLoading || view.subscribersUnavailable ||
      subscriberLocked(item) || !['pending', 'confirmed', 'suppressed'].includes(target) || target === item.status) return;
    if (unsubscribe && !window.confirm(t('subscriberUnsubscribeConfirm', {email: item.email || '—'}))) return;
    if (target === 'confirmed' && !draft.consent) {
      draft.message = 'subscriberConsentRequired'; draft.error = true;
      message('subscriber-management-status', draft.message, true); renderSubscribers(rowId); return;
    }
    const generation = adminGeneration, key = String(generation) + ':' + item.id;
    pendingSubscriberActions.add(key); subscriberLoadSequence += 1;
    draft.message = ''; draft.error = false; draft.pendingAction = action;
    renderSubscribers();
    try {
      const result = await api('/api/admin/subscribers', {method: 'POST', admin: true,
        body: unsubscribe ? {action: 'suppress', id: item.id} :
          {action: 'update_status', id: item.id, status: target, ...(target === 'confirmed' ? {consent: true} : {})}});
      if (generation !== adminGeneration || subscriberRowDrafts.get(item.id) !== draft) return;
      if (result?.status !== target) throw errorFor('subscriberSaveFailed');
      draft.value = target; draft.consent = false;
      draft.message = unsubscribe ? 'subscriberUnsubscribed' : 'subscriberStatusSaved';
      message('subscriber-management-status', draft.message);
      subscriberLoadSequence += 1;
      const refreshed = await reloadSubscriberList();
      if (generation !== adminGeneration || subscriberRowDrafts.get(item.id) !== draft) return;
      if (!refreshed) { draft.message = 'subscriberSavedRefreshFailed'; message('subscriber-management-status', draft.message, true); }
    } catch (error) {
      if (error.stale || generation !== adminGeneration || subscriberRowDrafts.get(item.id) !== draft) return;
      draft.message = subscriberErrorKey(error); draft.error = true;
      message('subscriber-management-status', draft.message, true);
    } finally {
      pendingSubscriberActions.delete(key);
      if (subscriberRowDrafts.get(item.id) === draft) {
        draft.pendingAction = '';
        if (generation !== adminGeneration && hasAdminSession()) {
          draft.message = 'subscriberSaveFailed'; draft.error = true;
          message('subscriber-management-status', draft.message, true);
        }
        renderSubscribers(generation === adminGeneration ? rowId : '');
      }
    }
  }
  // Client-side search and status filter: the admin API already returns the whole
  // (capped) list, so filtering never needs another request.
  const SUBSCRIBER_FILTER_ORDER = ['confirmed', 'seeded', 'pending', 'suppressed', 'unsubscribed'];
  const subscriberFilter = {query: '', status: 'all'};
  function subscriberSearchKey(value) {
    return String(value || '').normalize('NFKC').toLowerCase().replace(/\s+/g, '');
  }
  function filteredSubscribers(items) {
    const query = subscriberSearchKey(subscriberFilter.query);
    return items.filter(item => (subscriberFilter.status === 'all' || item.status === subscriberFilter.status)
      && (!query || subscriberSearchKey(item.email).includes(query)));
  }
  function renderSubscriberFilters(items, shown) {
    const select = $('subscriber-status-filter');
    const search = $('subscriber-search');
    if (!select || !search) return;
    const counts = new Map();
    for (const item of items) counts.set(item.status, (counts.get(item.status) || 0) + 1);
    const statuses = [...SUBSCRIBER_FILTER_ORDER.filter(status => counts.has(status)),
      ...[...counts.keys()].filter(status => !SUBSCRIBER_FILTER_ORDER.includes(status)).sort()];
    // Keep a chosen status visible (with 0) after its last record changes.
    if (subscriberFilter.status !== 'all' && !statuses.includes(subscriberFilter.status)) statuses.push(subscriberFilter.status);
    const options = [['all', t('subscriberFilterAll', {count: items.length})],
      ...statuses.map(status => [status, t('subscriberFilterOption',
        {label: t(STATE_KEYS[status] || 'stateUnknown'), count: counts.get(status) || 0})])];
    const signature = JSON.stringify(options);
    if (select.dataset.signature !== signature) {
      // Rebuild only when labels or counts change, so an open/focused menu is not reset.
      select.replaceChildren(...options.map(([value, label]) => {
        const option = document.createElement('option'); option.value = value; option.textContent = label; return option;
      }));
      select.dataset.signature = signature;
    }
    select.value = subscriberFilter.status;
    if (search.value !== subscriberFilter.query) search.value = subscriberFilter.query;
    // While the list is loading or unavailable there is nothing to filter: keep
    // the chosen filters, but disable the controls and drop stale counts.
    const ready = !view.subscribersLoading && !view.subscribersUnavailable;
    select.disabled = !ready; search.disabled = !ready;
    const filtering = subscriberFilter.status !== 'all' || subscriberSearchKey(subscriberFilter.query) !== '';
    $('subscriber-filter-count').textContent = ready && filtering ? t('subscriberShowing', {shown, total: items.length}) : '';
  }
  function resetSubscriberFilters() {
    subscriberFilter.query = ''; subscriberFilter.status = 'all';
    const select = $('subscriber-status-filter');
    if (select) { select.replaceChildren(); delete select.dataset.signature; }
    if ($('subscriber-search')) $('subscriber-search').value = '';
    if ($('subscriber-filter-count')) $('subscriber-filter-count').textContent = '';
  }
  function renderSubscribers(focusId = '') {
    renderCapacityNotice();
    renderSubscriberAdd();
    renderSubscriberImport();
    renderSubscriberExport();
    const tbody = $('subscribers-body');
    if (!tbody) return;
    tbody.replaceChildren();
    if (view.subscribersLoading) {
      $('subscriber-count').textContent = t('adminSubscribersLoading');
      renderSubscriberFilters([], 0);
      return;
    }
    if (view.subscribersUnavailable) {
      $('subscriber-count').textContent = t('subscribersUnavailable');
      renderSubscriberFilters([], 0);
      return;
    }
    const allItems = view.subscribers;
    $('subscriber-count').textContent = t('subscriberCount', {count: allItems.filter(item => item.status === 'confirmed').length});
    if (!allItems.length) {
      renderSubscriberFilters(allItems, 0);
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.colSpan = 3;
      cell.textContent = t('noSubscriptions');
      row.append(cell); tbody.append(row);
      return;
    }
    const items = filteredSubscribers(allItems);
    renderSubscriberFilters(allItems, items.length);
    if (!items.length) {
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.colSpan = 3;
      cell.textContent = t('subscriberNoMatch');
      row.append(cell); tbody.append(row);
      return;
    }
    for (const item of items) {
      const row = document.createElement('tr');
      const rowId = 'subscriber-row-' + encodeURIComponent(String(item.id));
      row.id = rowId; row.tabIndex = -1; row.className = 'subscriber-row';
      const email = document.createElement('td');
      email.textContent = item.email || '—';
      const state = document.createElement('td');
      const badge = document.createElement('span');
      badge.className = 'status-badge';
      badge.textContent = t(STATE_KEYS[item.status] || 'stateUnknown');
      state.append(badge);
      const action = document.createElement('td');
      if (!subscriberLocked(item)) {
        let draft = subscriberRowDrafts.get(item.id);
        if (!draft) {
          draft = {value: item.status, original: item.status, consent: false, message: '', error: false};
          subscriberRowDrafts.set(item.id, draft);
        } else {
          if (draft.value === draft.original && draft.original !== item.status) { draft.value = item.status; draft.consent = false; }
          draft.original = item.status;
        }
        const select = document.createElement('select');
        select.id = rowId + '-status'; select.className = 'subscriber-status-select';
        select.setAttribute('aria-label', t('subscriberStatusFor', {email: item.email || '—'}));
        const values = item.status === 'seeded' ? ['seeded', 'pending', 'confirmed', 'suppressed'] : ['pending', 'confirmed', 'suppressed'];
        for (const value of values) {
          const option = document.createElement('option'); option.value = value;
          option.textContent = t(STATE_KEYS[value]); select.append(option);
        }
        select.value = draft.value; select.disabled = subscriberMutationBusy();
        const feedback = document.createElement('span'); feedback.id = rowId + '-feedback';
        feedback.className = 'subscriber-row-feedback' + (draft.error ? ' error' : '');
        feedback.textContent = draft.message ? t(draft.message) : draft.value !== item.status ? t('subscriberUnsaved') : '';
        select.setAttribute('aria-describedby', feedback.id);
        select.addEventListener('change', () => {
          draft.value = select.value; draft.consent = false; draft.message = ''; draft.error = false;
          renderSubscribers(select.id);
        });
        state.replaceChildren(select);
        if (draft.value === 'confirmed' && draft.value !== item.status) {
          const label = document.createElement('label'); label.className = 'subscriber-consent subscriber-row-consent';
          const checkbox = document.createElement('input'); checkbox.type = 'checkbox'; checkbox.id = rowId + '-consent';
          checkbox.checked = draft.consent; checkbox.disabled = subscriberMutationBusy();
          checkbox.setAttribute('aria-label', t('subscriberConsentFor', {email: item.email || '—'}));
          const wording = document.createElement('span'); wording.textContent = t('subscriberRowConsent');
          checkbox.addEventListener('change', () => { draft.consent = checkbox.checked; renderSubscribers(checkbox.id); });
          label.append(checkbox, wording); state.append(label);
        }
        const button = document.createElement('button');
        button.className = 'button secondary subscriber-save';
        button.type = 'button';
        const ownBusy = pendingSubscriberActions.has(String(adminGeneration) + ':' + item.id);
        button.textContent = t(ownBusy && draft.pendingAction !== 'suppress' ? 'subscriberSaving' : 'subscriberSave');
        button.setAttribute('aria-label', t('subscriberSaveFor', {email: item.email || '—'}));
        button.setAttribute('aria-describedby', feedback.id);
        button.disabled = subscriberMutationBusy() || draft.value === item.status ||
          !['pending', 'confirmed', 'suppressed'].includes(draft.value) || (draft.value === 'confirmed' && !draft.consent);
        button.addEventListener('click', () => saveSubscriberStatus(item, draft, rowId));
        const unsubscribe = document.createElement('button');
        unsubscribe.type = 'button'; unsubscribe.className = 'button secondary subscriber-unsubscribe';
        unsubscribe.textContent = t(ownBusy && draft.pendingAction === 'suppress' ? 'subscriberUnsubscribing' : 'unsubscribeAction');
        unsubscribe.setAttribute('aria-label', t('subscriberUnsubscribeFor', {email: item.email || '—'}));
        unsubscribe.setAttribute('aria-describedby', feedback.id);
        unsubscribe.disabled = subscriberMutationBusy();
        unsubscribe.addEventListener('click', () => saveSubscriberStatus(item, draft, rowId, 'suppress'));
        const actions = document.createElement('div'); actions.className = 'subscriber-row-actions';
        actions.append(button, unsubscribe); action.append(actions, feedback);
      } else {
        const note = document.createElement('span'); note.className = 'small muted'; note.textContent = t('subscriberLocked'); action.append(note);
      }
      row.append(email, state, action); tbody.append(row);
    }
    if (focusId) $(focusId)?.focus({preventScroll: true});
  }
  function deliveryCount(value) {
    return Number.isSafeInteger(value) && value >= 0 ? String(value) : '—';
  }
  function deliveryDate(value) {
    // Keep the recorded date/offset; never guess a missing timezone.
    return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?)?$/.test(value) ? value : '—';
  }
  function deliveryCell(value, className = '') {
    const cell = document.createElement('td');
    cell.textContent = value;
    if (className) cell.className = className;
    return cell;
  }
  function deliveryEmptyRow(body, columns, key) {
    const row = document.createElement('tr');
    const cell = deliveryCell(t(key), 'delivery-empty');
    cell.colSpan = columns;
    row.append(cell); body.append(row);
  }
  function deliveryBadge(key) {
    const badge = document.createElement('span');
    badge.className = 'status-badge delivery-badge';
    badge.textContent = t(key);
    return badge;
  }
  function deliveryWorkflowKey(run) {
    const conclusions = {success: 'deliveryWorkflowSuccess', failure: 'deliveryWorkflowFailed',
      cancelled: 'stateCancelled', timed_out: 'stateTimedOut', skipped: 'stateSkipped',
      action_required: 'stateActionRequired', neutral: 'deliveryWorkflowNeutral',
      stale: 'deliveryWorkflowStale', startup_failure: 'deliveryWorkflowStartupFailed'};
    if (Object.hasOwn(conclusions, run.conclusion)) return conclusions[run.conclusion];
    const statuses = {queued: 'stateQueued', in_progress: 'stateInProgress', waiting: 'stateWaiting',
      pending: 'stateWaiting', requested: 'stateRequested'};
    return Object.hasOwn(statuses, run.status) ? statuses[run.status] : 'deliveryWorkflowUnknown';
  }
  function deliveryTaskKey(status) {
    const keys = {running: 'deliveryResultRunning', completed: 'deliveryResultCompleted',
      failed: 'deliveryResultFailed', needs_attention: 'deliveryNeedsAttention'};
    return Object.hasOwn(keys, status) ? keys[status] : 'deliveryUnknown';
  }
  function renderDeliveryRuns(report) {
    const body = $('delivery-runs-body');
    body.replaceChildren();
    if (!report.runs.length) {
      deliveryEmptyRow(body, 7, report.runs_unavailable ? 'deliveryRunsUnavailable' : 'deliveryNoRuns');
      return;
    }
    for (const run of report.runs) {
      if (!run || typeof run !== 'object' || Array.isArray(run)) continue;
      const row = document.createElement('tr');
      const identifier = Number.isSafeInteger(run.id) && run.id > 0 ? String(run.id) : '—';
      const linkCell = document.createElement('td');
      const safeURL = identifier !== '—' && run.html_url ===
        'https://github.com/Rexmiao/levyquant-digest/actions/runs/' + identifier;
      const link = document.createElement(safeURL ? 'a' : 'span');
      if (safeURL) { link.href = run.html_url; link.target = '_blank'; link.rel = 'noopener noreferrer'; }
      link.textContent = t('runLabel', {id: identifier});
      linkCell.append(link);
      const modeKeys = {send: 'deliveryModeSend', preview: 'deliveryModePreview',
        'preview-email': 'deliveryModePreviewEmail', 'smtp-test': 'deliveryModeSmtpTest'};
      const modeCell = document.createElement('td');
      modeCell.append(deliveryBadge(Object.hasOwn(modeKeys, run.mode) ? modeKeys[run.mode] : 'deliveryModeUnknown'));
      const countsCell = document.createElement('td');
      const counts = run.counts;
      if (!counts || typeof counts !== 'object' || Array.isArray(counts) ||
        !DELIVERY_COUNT_FIELDS.some(([key]) => deliveryCount(counts[key]) !== '—')) {
        countsCell.textContent = '—';
      } else {
        const details = document.createElement('details');
        details.className = 'delivery-count-details';
        const summary = document.createElement('summary');
        summary.textContent = t('deliveryCounts');
        const list = document.createElement('dl');
        for (const [key, label] of DELIVERY_COUNT_FIELDS) {
          const name = document.createElement('dt'); name.textContent = t(label);
          const count = document.createElement('dd'); count.textContent = deliveryCount(counts[key]);
          list.append(name, count);
        }
        details.append(summary, list); countsCell.append(details);
      }
      const diagnostics = [];
      if (DELIVERY_ERROR_TYPES.has(run.error_type)) diagnostics.push(run.error_type);
      if (DELIVERY_ERROR_CODES.has(run.error_code)) diagnostics.push(run.error_code);
      row.append(deliveryCell(deliveryDate(run.date)), linkCell, modeCell,
        deliveryCell(t(deliveryWorkflowKey(run)), 'delivery-result-cell'),
        deliveryCell(t(deliveryTaskKey(run.result_status)), 'delivery-result-cell'), countsCell,
        deliveryCell(diagnostics.length ? diagnostics.join(' / ') : '—', 'delivery-diagnostic'));
      body.append(row);
    }
  }
  function renderDeliveryReport() {
    renderCapacityNotice();
    const body = $('delivery-editions-body');
    if (!body) return;
    const runsBody = $('delivery-runs-body');
    body.replaceChildren(); runsBody.replaceChildren();
    const state = view.deliveryReportState;
    const busy = state === 'loading';
    for (const id of ['delivery-report-panel', 'delivery-runs-panel']) $(id).setAttribute('aria-busy', String(busy));
    const reportStatus = $('delivery-report-status');
    const runsStatus = $('delivery-runs-status');
    reportStatus.textContent = '';
    runsStatus.textContent = '';
    reportStatus.classList.toggle('error', state === 'unavailable');
    runsStatus.classList.toggle('warning', false);
    if (!hasAdminSession() || state === 'idle') return;
    if (busy || state === 'unavailable') {
      const key = busy ? 'deliveryLoading' : 'deliveryUnavailable';
      reportStatus.textContent = t(key);
      deliveryEmptyRow(body, 11, key); deliveryEmptyRow(runsBody, 7, key);
      return;
    }
    const report = view.deliveryReport;
    if (!report) return;
    if (report.runs_unavailable) {
      runsStatus.textContent = t('deliveryRunsUnavailable');
      runsStatus.classList.toggle('warning', true);
    }
    if (!report.editions.length) deliveryEmptyRow(body, 11, 'deliveryNoEditions');
    for (const edition of report.editions) {
      if (!edition || typeof edition !== 'object' || edition.mode !== 'send') continue;
      const row = document.createElement('tr');
      const stateCell = document.createElement('td');
      stateCell.className = 'delivery-edition-state';
      stateCell.append(deliveryBadge(edition.status === 'completed' ? 'deliveryEditionCompleted' : deliveryTaskKey(edition.status)));
      if (edition.legacy_counts === true) {
        const legacy = document.createElement('span');
        legacy.className = 'delivery-legacy-note';
        legacy.textContent = t('deliveryLegacyCounts'); stateCell.append(legacy);
      }
      row.append(deliveryCell(deliveryDate(edition.date)), stateCell);
      for (const [key] of DELIVERY_COUNT_FIELDS) {
        const cell = deliveryCell(deliveryCount(edition[key]), 'delivery-number');
        if (key === 'internal_count') cell.classList.add('delivery-internal-count');
        row.append(cell);
      }
      body.append(row);
    }
    renderDeliveryRuns(report);
  }
  function deliveryReportResponse(value) {
    if (!value || !Array.isArray(value.editions) || !Array.isArray(value.runs) || value.window_days !== 7 ||
      value.editions.length > 7 || value.runs.length > 50 || typeof value.runs_unavailable !== 'boolean' ||
      value.editions.some(edition => !edition || typeof edition !== 'object' || Array.isArray(edition) || edition.mode !== 'send') ||
      value.runs.some(run => !run || typeof run !== 'object' || Array.isArray(run))) {
      throw errorFor('deliveryUnavailable');
    }
    return value;
  }
  async function loadDeliveryReport() {
    if (!hasAdminSession()) return;
    const generation = adminGeneration;
    const sequence = ++deliveryLoadSequence;
    view.deliveryReport = null;
    view.deliveryReportState = 'loading';
    renderDeliveryReport();
    try {
      const report = deliveryReportResponse(await api('/api/admin/delivery-report', {admin: true}));
      if (generation !== adminGeneration || sequence !== deliveryLoadSequence) return;
      view.deliveryReport = report;
      view.deliveryReportState = 'loaded';
    } catch (error) {
      if (error.stale || generation !== adminGeneration || sequence !== deliveryLoadSequence) return;
      view.deliveryReport = null;
      view.deliveryReportState = 'unavailable';
    }
    renderDeliveryReport();
  }
  function renderAdminStatus() {
    const status = view.adminStatus;
    if (!$('admin-status')) return;
    if (view.adminStatusUnavailable || !status) {
      $('admin-status').textContent = t(view.adminStatusUnavailable ? 'adminStatusUnavailable' : 'adminStatusLoading');
      return;
    }
    $('admin-status').textContent = Array.isArray(status.missing) && status.missing.length ?
      t('adminMissing', {names: status.missing.join(language === 'zh' ? '、' : ', ')}) : t('adminConnected');
    if (view.subscribersUnavailable) $('admin-status').textContent += ' ' + t('stateReadFailed');
    if (status.admin_origins && status.admin_origins.invalid === true) $('admin-status').textContent += ' ' + t('adminOriginsInvalid');
  }
  function emptyMoomooSettings() {
    return {status: 'unavailable', revision: null, savedQueries: [], draft: ''};
  }
  function moomooQueriesFromDraft(draft) {
    const lines = draft.split(/\r?\n/);
    if (lines.some(value => MOOMOO_QUERY_CONTROL_CHARS.test(value))) return null;
    const queries = lines.map(value => value.trim()).filter(Boolean);
    if (queries.length < 1 || queries.length > MOOMOO_MAX_QUERIES || queries.some(value =>
      Array.from(value).length > 200)) return null;
    return queries;
  }
  function moomooSettingsResponse(value) {
    if (!value || !Array.isArray(value.queries) || value.queries.length < 1 || value.queries.length > MOOMOO_MAX_QUERIES ||
      !Number.isSafeInteger(value.revision) || value.revision < 0 || value.queries.some(query =>
        typeof query !== 'string' || !query || query !== query.trim() || Array.from(query).length > 200 ||
        MOOMOO_QUERY_CONTROL_CHARS.test(query))) throw errorFor('moomooUnavailable');
    return {queries: [...value.queries], revision: value.revision};
  }
  function moomooDraftIsDirty(state = moomooSettings) {
    const queries = moomooQueriesFromDraft(state.draft);
    return queries === null || JSON.stringify(queries) !== JSON.stringify(state.savedQueries);
  }
  function renderMoomooSettings() {
    const field = $('moomoo-queries');
    if (!field) return;
    const state = moomooSettings;
    const busy = ['loading', 'saving'].includes(state.status);
    const blocked = ['unavailable', 'conflict', 'invalid'].includes(state.status);
    const valid = moomooQueriesFromDraft(state.draft) !== null;
    if (field.value !== state.draft) field.value = state.draft;
    field.disabled = !hasAdminSession() || state.revision === null || busy;
    field.setAttribute('aria-invalid', String(state.status === 'invalid'));
    $('moomoo-settings-form').setAttribute('aria-busy', String(busy));
    $('moomoo-save-button').disabled = !hasAdminSession() || busy || blocked || !valid ||
      state.revision === null || !moomooDraftIsDirty(state);
    $('moomoo-save-button').textContent = t(state.status === 'saving' ? 'moomooSaving' : 'moomooSave');
    $('moomoo-refresh-button').disabled = !hasAdminSession() || busy;
    const statusKeys = {loading: 'moomooLoading', loaded: 'moomooLoaded', dirty: 'moomooDirty',
      saving: 'moomooSaving', saved: 'moomooSaved', conflict: 'moomooConflict',
      unavailable: 'moomooUnavailable', invalid: 'moomooInvalid'};
    const statusNode = $('moomoo-settings-status');
    statusNode.textContent = hasAdminSession() ? t(statusKeys[state.status] || 'moomooUnavailable') : '';
    statusNode.classList.toggle('error', ['conflict', 'unavailable', 'invalid'].includes(state.status));
    statusNode.classList.toggle('success', state.status === 'saved');
  }
  async function loadMoomooSettings({replaceDraft = false} = {}) {
    if (!hasAdminSession() || moomooSettings.status === 'saving') return;
    const generation = adminGeneration;
    const sequence = ++moomooLoadSequence;
    const state = moomooSettings;
    const keepDraft = !replaceDraft && state.revision !== null && moomooDraftIsDirty(state);
    const draft = state.draft;
    state.status = 'loading';
    renderMoomooSettings();
    try {
      const result = moomooSettingsResponse(await api('/api/admin/moomoo-settings', {admin: true}));
      if (generation !== adminGeneration || sequence !== moomooLoadSequence || state !== moomooSettings) return;
      state.revision = result.revision;
      state.savedQueries = result.queries;
      state.draft = keepDraft ? draft : result.queries.join('\n');
      state.status = moomooDraftIsDirty(state) ? 'dirty' : 'loaded';
      renderMoomooSettings();
    } catch (error) {
      if (error.stale || generation !== adminGeneration || sequence !== moomooLoadSequence || state !== moomooSettings) return;
      state.status = 'unavailable';
      renderMoomooSettings();
    }
  }
  async function saveMoomooSettings() {
    const state = moomooSettings;
    const queries = moomooQueriesFromDraft(state.draft);
    if (!hasAdminSession() || state.revision === null || !queries || !moomooDraftIsDirty(state) ||
      ['loading', 'saving', 'unavailable', 'conflict', 'invalid'].includes(state.status)) return;
    const generation = adminGeneration;
    const revision = state.revision;
    state.status = 'saving';
    renderMoomooSettings();
    try {
      const result = moomooSettingsResponse(await api('/api/admin/moomoo-settings', {
        method: 'POST', admin: true, body: {queries, revision}
      }));
      if (generation !== adminGeneration || state !== moomooSettings) return;
      if (result.revision !== revision + 1) throw errorFor('moomooUnavailable');
      state.revision = result.revision;
      state.savedQueries = result.queries;
      state.draft = result.queries.join('\n');
      state.status = 'saved';
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== moomooSettings) return;
      state.status = error.status === 409 ? 'conflict' : error.status === 400 ? 'invalid' : 'unavailable';
    }
    if (generation === adminGeneration && state === moomooSettings) renderMoomooSettings();
  }
  // --- Editor's picks (admin) ---
  function emptyPicks() {
    return {status: 'idle', revision: null, picks: [], busy: false, preview: null, statusKey: '', error: false, values: {}};
  }
  let picks = emptyPicks();
  let picksSequence = 0;
  function picksResponse(value) {
    if (!value || !Number.isSafeInteger(value.revision) || value.revision < 0 || !Array.isArray(value.picks)) throw errorFor('picksUnavailable');
    return {revision: value.revision, picks: value.picks.filter(row => row && typeof row.id === 'string' && typeof row.url === 'string')};
  }
  function setPickStatus(key, error = false, values = {}) { picks.statusKey = key; picks.error = error; picks.values = values; }
  function renderPicks() {
    const list = $('picks-list');
    if (!list) return;
    const state = picks, signedIn = hasAdminSession();
    const url = $('pick-url').value.trim();
    const preview = state.preview && state.preview.url === url ? state.preview : null;
    $('pick-read-button').disabled = !signedIn || state.busy || !/^https:\/\/\S+$/.test(url);
    $('pick-read-button').textContent = t(state.busy === 'reading' ? 'picksReading' : 'picksRead');
    $('pick-preview').hidden = !preview || preview.status !== 'ok';
    $('pick-title-field').hidden = !preview || preview.status !== 'unreadable';
    if (preview && preview.status === 'ok') {
      $('pick-preview-label').textContent = t('picksPreviewOk');
      $('pick-preview-title').textContent = preview.page.title || '';
      $('pick-preview-description').textContent = preview.page.description || '';
      $('pick-preview-site').textContent = preview.page.site_name || '';
    }
    const needsTitle = preview && preview.status === 'unreadable';
    $('pick-add-button').disabled = !signedIn || !!state.busy || state.revision === null || !preview ||
      (needsTitle && !$('pick-title').value.trim());
    $('pick-add-button').textContent = t(state.busy === 'adding' ? 'picksAdding' : 'picksAdd');
    for (const id of ['pick-url', 'pick-note-zh', 'pick-note-en', 'pick-title']) $(id).disabled = !signedIn || !!state.busy;
    const status = $('pick-status');
    status.textContent = signedIn && state.statusKey ? t(state.statusKey, state.values) : '';
    status.classList.toggle('error', state.error);
    status.classList.toggle('success', !state.error && !!state.statusKey && !['picksReading', 'picksAdding'].includes(state.statusKey));
    if (!signedIn || state.revision === null) { list.replaceChildren(); return; }
    if (!state.picks.length) {
      const li = document.createElement('li'); li.className = 'small muted'; li.textContent = t('picksEmpty');
      list.replaceChildren(li); return;
    }
    list.replaceChildren(...state.picks.map(row => {
      const li = document.createElement('li');
      li.className = 'pick-row pick-' + row.status;
      const link = document.createElement('a');
      link.href = row.url; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.className = 'pick-row-title';
      link.textContent = row.title || row.url;
      const meta = document.createElement('p');
      meta.className = 'small muted';
      meta.textContent = [row.site_name, row.scope === 'editor_title' ? t('picksHeadlineOnly') : '',
        t('picksStatus_' + row.status, {date: row.used_on || ''})].filter(Boolean).join(' · ');
      li.append(link, meta);
      const note = [row.note_zh, row.note_en].filter(Boolean).join(' / ');
      if (note) { const p = document.createElement('p'); p.className = 'small pick-row-note'; p.textContent = note; li.append(p); }
      if (row.status !== 'used') {
        const remove = document.createElement('button');
        remove.type = 'button'; remove.className = 'button secondary small-button'; remove.textContent = t('picksDelete');
        remove.disabled = !!state.busy;
        remove.addEventListener('click', () => deletePick(row));
        li.append(remove);
      }
      return li;
    }));
  }
  async function loadPicks() {
    if (!hasAdminSession()) return;
    const generation = adminGeneration, sequence = ++picksSequence, state = picks;
    try {
      const result = picksResponse(await api('/api/admin/editor-picks', {admin: true}));
      if (generation !== adminGeneration || sequence !== picksSequence || state !== picks) return;
      Object.assign(state, result);
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== picks) return;
      setPickStatus('picksUnavailable', true);
    }
    renderPicks();
  }
  async function readPickPage() {
    const url = $('pick-url').value.trim();
    if (!hasAdminSession() || picks.busy || !/^https:\/\/\S+$/.test(url)) { setPickStatus('picksInvalidUrl', true); renderPicks(); return; }
    const generation = adminGeneration, state = picks;
    state.busy = 'reading'; setPickStatus('picksReading'); renderPicks();
    try {
      const result = await api('/api/admin/editor-picks/preview', {method: 'POST', admin: true, body: {url}});
      if (generation !== adminGeneration || state !== picks) return;
      if (result.status === 'ok' && result.page && typeof result.page.title === 'string') {
        state.preview = {url, status: 'ok', page: result.page}; setPickStatus('');
      } else {
        state.preview = {url, status: 'unreadable'};
        const reason = TEXT.en['picksReason_' + result.reason] ? t('picksReason_' + result.reason) : t('picksReason_page_unreachable');
        setPickStatus('picksPreviewUnreadable', true, {reason});
      }
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== picks) return;
      state.preview = null; setPickStatus(error.status === 400 ? 'picksInvalidUrl' : 'picksUnavailable', true);
    } finally {
      if (generation === adminGeneration && state === picks) { state.busy = false; renderPicks(); }
    }
  }
  async function savePickChange(change, successKey) {
    const state = picks;
    if (!hasAdminSession() || state.busy || state.revision === null) return false;
    const generation = adminGeneration;
    state.busy = 'adding'; if (change.action === 'add') setPickStatus('picksAdding'); renderPicks();
    let saved = false;
    try {
      const result = picksResponse(await api('/api/admin/editor-picks', {method: 'POST', admin: true, body: {revision: state.revision, change}}));
      if (generation !== adminGeneration || state !== picks) return false;
      Object.assign(state, result); setPickStatus(successKey); saved = true;
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== picks) return false;
      const code = error.pickCode;
      setPickStatus(error.status === 409 ? 'picksConflict' : code === 'duplicate_pick' ? 'picksDuplicate' :
        code === 'title_required' ? 'picksTitleRequired' : error.status === 400 ? 'picksInvalidUrl' : 'picksUnavailable', true);
      if (error.status === 409) { state.busy = false; await loadPicks(); }
    } finally {
      if (generation === adminGeneration && state === picks) { state.busy = false; renderPicks(); }
    }
    return saved;
  }
  async function submitPick() {
    const url = $('pick-url').value.trim();
    const preview = picks.preview && picks.preview.url === url ? picks.preview : null;
    if (!preview) { setPickStatus('picksNeedRead', true); renderPicks(); return; }
    const change = {action: 'add', url, note_zh: $('pick-note-zh').value, note_en: $('pick-note-en').value};
    if (preview.status === 'unreadable') {
      change.title = $('pick-title').value.trim();
      if (!change.title) { setPickStatus('picksTitleRequired', true); renderPicks(); return; }
    }
    if (await savePickChange(change, 'picksAdded')) {
      for (const id of ['pick-url', 'pick-title', 'pick-note-zh', 'pick-note-en']) $(id).value = '';
      picks.preview = null; renderPicks();
    }
  }
  async function deletePick(row) {
    if (!window.confirm(t('picksDeleteConfirm'))) return;
    await savePickChange({action: 'delete', id: row.id}, 'picksDeleted');
  }
  function emptyKeyDates() {
    return {status: 'idle', revision: null, events: [], monthNotes: {}, gaps: [], editing: null, busy: false,
      formStatus: '', formError: false, monthStatus: '', monthError: false};
  }
  function keyDatesResponse(value) {
    if (!value || !Number.isSafeInteger(value.revision) || value.revision < 0 || !Array.isArray(value.events) ||
      typeof value.month_notes !== 'object' || value.month_notes === null) throw errorFor('keyDatesUnavailable');
    const events = value.events.filter(row => row && typeof row.id === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(row.date || '') &&
      KEY_DATE_CATEGORIES.includes(row.category) && [1, 2, 3].includes(row.importance));
    return {revision: value.revision, events, monthNotes: value.month_notes,
      gaps: Array.isArray(value.gaps) ? value.gaps.filter(gap => typeof gap === 'string') : []};
  }
  function keyDateTitle(row) {
    return (language === 'zh' ? row.title_zh || row.title_en : row.title_en || row.title_zh) || '';
  }
  function renderKeyDates() {
    const body = $('key-dates-body');
    if (!body) return;
    const state = keyDates;
    const signedIn = hasAdminSession();
    const rows = [];
    for (const row of state.events) {
      const tr = document.createElement('tr');
      const date = document.createElement('td');
      date.textContent = row.date + (row.time ? ' ' + row.time : '');
      const event = document.createElement('td');
      const title = document.createElement('div');
      title.textContent = keyDateTitle(row);
      const meta = document.createElement('div');
      meta.className = 'small muted';
      meta.textContent = t('keyCategory_' + row.category) + (row.status === 'tentative' ? ' · ' + t('keyDatesTentative') : '');
      event.append(title, meta);
      const note = language === 'zh' ? row.note_zh : row.note_en;
      if (note) {
        const noteNode = document.createElement('div');
        noteNode.className = 'small key-date-note';
        noteNode.textContent = note;
        event.append(noteNode);
      }
      if (row.source_url && /^https:\/\//.test(row.source_url)) {
        const link = document.createElement('a');
        link.href = row.source_url; link.target = '_blank'; link.rel = 'noopener noreferrer';
        link.className = 'small text-link'; link.textContent = row.source_name || row.source_url;
        event.append(document.createElement('br'), link);
      }
      const importance = document.createElement('td');
      importance.textContent = t('keyDatesImportance' + row.importance);
      const origin = document.createElement('td');
      const badge = document.createElement('span');
      badge.className = 'status-badge' + (row.origin === 'manual' ? ' internal-badge' : '');
      badge.textContent = t(row.origin === 'manual' ? 'keyDatesManual' : 'keyDatesOfficial');
      origin.append(badge);
      const actions = document.createElement('td');
      const edit = document.createElement('button');
      edit.type = 'button'; edit.className = 'button secondary small-button';
      edit.textContent = t(row.origin === 'manual' ? 'keyDatesEdit' : 'keyDatesAnnotate');
      edit.disabled = !signedIn || state.busy || state.revision === null;
      edit.addEventListener('click', () => startKeyDateEdit(row));
      actions.append(edit);
      if (row.origin === 'manual') {
        const remove = document.createElement('button');
        remove.type = 'button'; remove.className = 'button secondary small-button';
        remove.textContent = t('keyDatesDelete');
        remove.disabled = !signedIn || state.busy || state.revision === null;
        remove.addEventListener('click', () => deleteKeyDate(row));
        actions.append(' ', remove);
      }
      tr.append(date, event, importance, origin, actions);
      rows.push(tr);
    }
    body.replaceChildren(...rows);
    const status = $('key-dates-status');
    let text = '';
    if (signedIn) {
      text = state.status === 'loading' ? t('keyDatesLoading') : state.status === 'unavailable' ? t('keyDatesUnavailable') :
        state.status === 'conflict' ? t('keyDatesConflict') :
        state.events.length ? t('keyDatesLoaded', {count: state.events.length}) : state.status === 'idle' ? '' : t('keyDatesEmpty');
      if (state.gaps.length && state.status !== 'unavailable') text += ' ' + t('keyDatesGaps', {names: state.gaps.join(language === 'zh' ? '、' : ', ')});
    }
    status.textContent = text;
    status.classList.toggle('error', ['unavailable', 'conflict'].includes(state.status));
    const select = $('key-date-category');
    if (select.options.length !== KEY_DATE_CATEGORIES.length) {
      select.replaceChildren(...KEY_DATE_CATEGORIES.map(value => new Option(value, value)));
      select.value = 'other';
    }
    for (const option of select.options) option.textContent = t('keyCategory_' + option.value);
    const editing = state.editing;
    const official = editing && editing.origin !== 'manual';
    for (const id of ['key-date-date', 'key-date-time', 'key-date-category', 'key-date-status-choice', 'key-date-tickers',
      'key-date-title-zh', 'key-date-title-en', 'key-date-source-url', 'key-date-source-name']) {
      $(id).disabled = !signedIn || state.busy || official;
    }
    for (const id of ['key-date-importance', 'key-date-note-zh', 'key-date-note-en', 'key-month', 'key-month-zh', 'key-month-en']) {
      $(id).disabled = !signedIn || state.busy;
    }
    $('key-date-form-title').textContent = t(!editing ? 'keyDatesAddTitle' : official ? 'keyDatesAnnotateTitle' : 'keyDatesEditTitle');
    $('key-date-save-button').textContent = t(state.busy ? 'keyDatesSaving' : editing ? 'keyDatesSave' : 'keyDatesAdd');
    $('key-date-save-button').disabled = !signedIn || state.busy || state.revision === null;
    $('key-date-cancel-button').hidden = !editing;
    $('key-month-save-button').disabled = !signedIn || state.busy || state.revision === null || !$('key-month').value;
    const formStatus = $('key-date-form-status');
    formStatus.textContent = signedIn && state.formStatus ? t(state.formStatus) : '';
    formStatus.classList.toggle('error', state.formError);
    formStatus.classList.toggle('success', !state.formError && !!state.formStatus);
    const monthStatus = $('key-month-status');
    monthStatus.textContent = signedIn && state.monthStatus ? t(state.monthStatus) : '';
    monthStatus.classList.toggle('error', state.monthError);
    monthStatus.classList.toggle('success', !state.monthError && !!state.monthStatus);
  }
  function resetKeyDateForm() {
    if (!$('key-date-form')) return;
    for (const id of ['key-date-date', 'key-date-time', 'key-date-tickers', 'key-date-title-zh', 'key-date-title-en',
      'key-date-source-url', 'key-date-source-name', 'key-date-note-zh', 'key-date-note-en']) $(id).value = '';
    $('key-date-category').value = 'other';
    $('key-date-importance').value = '2';
    $('key-date-status-choice').value = 'confirmed';
    keyDates.editing = null;
  }
  function fillKeyMonth() {
    const month = $('key-month').value;
    const note = (keyDates.monthNotes || {})[month] || {};
    $('key-month-zh').value = note.zh || '';
    $('key-month-en').value = note.en || '';
  }
  function startKeyDateEdit(row) {
    resetKeyDateForm();
    keyDates.editing = {id: row.id, origin: row.origin};
    $('key-date-date').value = row.date;
    $('key-date-time').value = row.time || '';
    $('key-date-category').value = row.category;
    $('key-date-importance').value = String(row.importance);
    $('key-date-status-choice').value = row.status === 'tentative' ? 'tentative' : 'confirmed';
    $('key-date-tickers').value = (row.tickers || []).join(', ');
    $('key-date-title-zh').value = row.title_zh || '';
    $('key-date-title-en').value = row.title_en || '';
    $('key-date-source-url').value = row.source_url || '';
    $('key-date-source-name').value = row.source_name || '';
    $('key-date-note-zh').value = row.note_zh || '';
    $('key-date-note-en').value = row.note_en || '';
    keyDates.formStatus = '';
    renderKeyDates();
    $('key-date-form').scrollIntoView({behavior: 'smooth', block: 'start'});
  }
  async function loadKeyDates() {
    if (!hasAdminSession()) return;
    const generation = adminGeneration;
    const sequence = ++keyDatesSequence;
    const state = keyDates;
    state.status = 'loading';
    renderKeyDates();
    try {
      const result = keyDatesResponse(await api('/api/admin/key-dates', {admin: true}));
      if (generation !== adminGeneration || sequence !== keyDatesSequence || state !== keyDates) return;
      Object.assign(state, result, {status: 'loaded'});
      if (!$('key-month').value) {
        $('key-month').value = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit'}).format(new Date());
      }
      fillKeyMonth();
    } catch (error) {
      if (error.stale || generation !== adminGeneration || sequence !== keyDatesSequence || state !== keyDates) return;
      state.status = 'unavailable';
    }
    renderKeyDates();
  }
  async function saveKeyDateChange(change, target) {
    const state = keyDates;
    if (!hasAdminSession() || state.busy || state.revision === null) return false;
    const generation = adminGeneration;
    state.busy = true;
    state[target + 'Status'] = 'keyDatesSaving'; state[target + 'Error'] = false;
    renderKeyDates();
    let saved = false;
    try {
      const result = keyDatesResponse(await api('/api/admin/key-dates', {method: 'POST', admin: true,
        body: {revision: state.revision, change}}));
      if (generation !== adminGeneration || state !== keyDates) return false;
      Object.assign(state, result, {status: 'loaded'});
      state[target + 'Status'] = 'keyDatesSaved';
      saved = true;
    } catch (error) {
      if (error.stale || generation !== adminGeneration || state !== keyDates) return false;
      state[target + 'Status'] = error.status === 409 ? 'keyDatesConflict' : error.status === 400 ? 'keyDatesInvalid' : 'keyDatesUnavailable';
      state[target + 'Error'] = true;
      if (error.status === 409) { state.busy = false; await loadKeyDates(); }
    } finally {
      if (generation === adminGeneration && state === keyDates) { state.busy = false; renderKeyDates(); }
    }
    return saved;
  }
  async function submitKeyDate() {
    const editing = keyDates.editing;
    const importance = Number($('key-date-importance').value);
    let change;
    if (editing && editing.origin !== 'manual') {
      change = {action: 'annotate', id: editing.id, annotation: {importance,
        note_zh: $('key-date-note-zh').value, note_en: $('key-date-note-en').value}};
    } else {
      const event = {date: $('key-date-date').value, time: $('key-date-time').value || null,
        category: $('key-date-category').value, importance, status: $('key-date-status-choice').value,
        tickers: $('key-date-tickers').value.toUpperCase().split(/[\s,，;；]+/).filter(Boolean),
        title_zh: $('key-date-title-zh').value, title_en: $('key-date-title-en').value,
        source_url: $('key-date-source-url').value.trim(), source_name: $('key-date-source-name').value,
        note_zh: $('key-date-note-zh').value, note_en: $('key-date-note-en').value};
      if (!/^\d{4}-\d{2}-\d{2}$/.test(event.date) || !(event.title_zh.trim() || event.title_en.trim()) ||
        !/^https:\/\/\S+$/.test(event.source_url)) {
        keyDates.formStatus = 'keyDatesInvalid'; keyDates.formError = true; renderKeyDates(); return;
      }
      change = editing ? {action: 'update', id: editing.id, event} : {action: 'add', event};
    }
    if (await saveKeyDateChange(change, 'form')) { resetKeyDateForm(); renderKeyDates(); }
  }
  async function deleteKeyDate(row) {
    if (row.origin !== 'manual' || !window.confirm(t('keyDatesDeleteConfirm'))) return;
    if (await saveKeyDateChange({action: 'delete', id: row.id}, 'form') && keyDates.editing?.id === row.id) {
      resetKeyDateForm(); renderKeyDates();
    }
  }
  function isCurrentAdminRefresh(generation, sequence) {
    return generation === adminGeneration && sequence === adminRefreshSequence;
  }
  async function loadAdminStatus(generation, sequence) {
    try {
      const status = await api('/api/admin/status', {admin: true});
      if (!isCurrentAdminRefresh(generation, sequence)) return;
      view.adminStatus = status;
      view.runs = Array.isArray(status.runs) ? status.runs : [];
      view.runsUnavailable = !!status.runs_error;
      renderAdminStatus();
      renderDeliveryReport();
    } catch (error) {
      if (!isCurrentAdminRefresh(generation, sequence)) return;
      view.adminStatusUnavailable = true;
      renderAdminStatus();
      throw error;
    }
  }
  async function loadAdminSubscribers(generation) {
    const sequence = ++subscriberLoadSequence;
    const current = () => generation === adminGeneration && sequence === subscriberLoadSequence && hasAdminSession();
    try {
      const list = await api('/api/admin/subscribers', {admin: true});
      if (!current()) return false;
      if (!list || !Array.isArray(list.subscribers)) throw errorFor('subscribersUnavailable');
      view.subscribers = list.subscribers;
      view.subscribersUnavailable = false;
      return true;
    } catch (error) {
      if (!current()) return false;
      view.subscribers = [];
      view.subscribersUnavailable = true;
      if (error.status !== 503) throw error;
      return false;
    } finally {
      if (current()) {
        view.subscribersLoading = false;
        renderSubscribers();
        renderAdminStatus();
      }
    }
  }
  async function refreshAdmin() {
    if (!hasAdminSession()) return;
    const generation = adminGeneration;
    const sequence = ++adminRefreshSequence;
    view.adminStatusUnavailable = false;
    view.subscribersLoading = true;
    renderAdminStatus();
    renderSubscribers();
    const status = loadAdminStatus(generation, sequence);
    const subscribers = loadAdminSubscribers(generation);
    loadDeliveryReport();
    loadMoomooSettings();
    loadKeyDates();
    loadPicks();
    await Promise.all([status, subscribers]);
  }
  async function pollPreview(attempt = 0) {
    try {
      const data = await api('/api/admin/preview', {admin: true});
      if (data.status === 'ready' && showPreview('private-preview', data.preview || data)) {
        $('private-preview-panel').hidden = false;
        $('private-preview-date').textContent = (data.preview || data).date || '';
        $('publish-button').disabled = false;
        $('generate-button').disabled = false;
        message('action-status', 'previewReady');
      } else if (['failed', 'error'].includes(data.status)) {
        throw errorFor('previewFailed');
      } else if (attempt < 180 && hasAdminSession()) {
        previewTimer = setTimeout(() => pollPreview(attempt + 1), 3000);
      } else {
        $('generate-button').disabled = false;
        message('action-status', 'previewPending', true);
      }
    } catch (error) {
      if (error.stale) return;
      $('generate-button').disabled = false;
      showError('action-status', error);
    }
  }
  function adminPage() {
    $('subscriber-emails').addEventListener('input', event => {
      if (subscriberMutationBusy()) return;
      subscriberAdd.emails = event.target.value;
      subscriberAdd.consent = false; subscriberAdd.message = ''; subscriberAdd.error = false;
      renderSubscriberAdd();
    });
    $('subscriber-add-status-choice').addEventListener('change', event => {
      if (subscriberMutationBusy()) return;
      subscriberAdd.status = event.target.value;
      subscriberAdd.consent = subscriberAdd.status === 'confirmed'; subscriberAdd.message = ''; subscriberAdd.error = false;
      renderSubscriberAdd();
    });
    $('subscriber-add-consent').addEventListener('change', event => {
      if (subscriberMutationBusy()) return;
      subscriberAdd.consent = event.target.checked; subscriberAdd.message = ''; subscriberAdd.error = false;
      renderSubscriberAdd();
    });
    $('subscriber-add-form').addEventListener('submit', event => { event.preventDefault(); addSubscribers(); });
    $('subscriber-import-file').addEventListener('change', readSubscriberImportFile);
    $('subscriber-import-status-choice').addEventListener('change', event => {
      if (subscriberMutationBusy()) return;
      subscriberImport.status = event.target.value;
      subscriberImport.consent = subscriberImport.status === 'confirmed'; subscriberImport.message = ''; subscriberImport.error = false;
      renderSubscriberImport();
    });
    $('subscriber-import-consent').addEventListener('change', event => {
      if (subscriberMutationBusy()) return;
      subscriberImport.consent = event.target.checked; subscriberImport.message = ''; subscriberImport.error = false;
      renderSubscriberImport();
    });
    $('subscriber-import-form').addEventListener('submit', event => { event.preventDefault(); importSubscribers(); });
    $('subscriber-export-button').addEventListener('click', exportSubscribers);
    $('admin-login-email').addEventListener('input', event => {
      if (emailLogin.requestBusy || emailLogin.verifyBusy || recoveryLoginBusy || logoutBusy || adminSessionRestoring) return;
      if (emailLogin.email !== event.target.value && emailLogin.challengeId) {
        emailLogin.challengeId = null;
        emailLogin.code = '';
      }
      emailLogin.email = event.target.value;
      renderEmailLogin();
    });
    $('admin-login-code').addEventListener('input', event => {
      emailLogin.code = event.target.value;
      renderEmailLogin();
    });
    $('admin-email-login-form').addEventListener('submit', event => {
      event.preventDefault(); requestAdminCode();
    });
    $('admin-code-login-form').addEventListener('submit', event => {
      event.preventDefault(); verifyAdminCode();
    });
    $('admin-resend-code-button').addEventListener('click', requestAdminCode);
    $('subscriber-search').addEventListener('input', event => {
      subscriberFilter.query = event.target.value.slice(0, 254);
      renderSubscribers();
    });
    $('subscriber-search').addEventListener('keydown', event => {
      if (event.key === 'Escape' && event.target.value) {
        event.preventDefault(); subscriberFilter.query = ''; renderSubscribers();
      }
    });
    $('subscriber-status-filter').addEventListener('change', event => {
      subscriberFilter.status = event.target.value || 'all';
      renderSubscribers();
    });
    $('moomoo-queries').addEventListener('input', event => {
      const state = moomooSettings;
      if (['loading', 'saving'].includes(state.status)) return;
      state.draft = event.target.value;
      if (!['conflict', 'unavailable'].includes(state.status)) {
        state.status = !moomooQueriesFromDraft(state.draft) ? 'invalid' :
          moomooDraftIsDirty(state) ? 'dirty' : 'loaded';
      }
      renderMoomooSettings();
    });
    $('moomoo-settings-form').addEventListener('submit', event => {
      event.preventDefault();
      saveMoomooSettings();
    });
    $('moomoo-refresh-button').addEventListener('click', () => loadMoomooSettings({replaceDraft: true}));
    $('key-date-form').addEventListener('submit', event => { event.preventDefault(); submitKeyDate(); });
    $('pick-form').addEventListener('submit', event => { event.preventDefault(); submitPick(); });
    $('pick-read-button').addEventListener('click', readPickPage);
    $('pick-url').addEventListener('input', () => { if (!picks.busy) { setPickStatus(''); renderPicks(); } });
    $('pick-url').addEventListener('keydown', event => {
      if (event.key === 'Enter') { event.preventDefault(); readPickPage(); }
    });
    $('pick-title').addEventListener('input', renderPicks);
    $('key-date-cancel-button').addEventListener('click', () => {
      resetKeyDateForm(); keyDates.formStatus = ''; renderKeyDates();
    });
    $('key-month').addEventListener('change', () => { fillKeyMonth(); keyDates.monthStatus = ''; renderKeyDates(); });
    $('key-month-form').addEventListener('submit', event => {
      event.preventDefault();
      const month = $('key-month').value;
      if (!/^\d{4}-\d{2}$/.test(month)) return;
      saveKeyDateChange({action: 'month_note', month, note: {zh: $('key-month-zh').value, en: $('key-month-en').value}}, 'month');
    });
    $('login-form').addEventListener('submit', async event => {
      event.preventDefault();
      if (emailLogin.requestBusy || emailLogin.verifyBusy || recoveryLoginBusy || logoutBusy || adminSessionRestoring) return;
      const generation = ++adminGeneration;
      emailLoginSequence += 1;
      const token = $('admin-token').value.trim();
      $('admin-token').value = '';
      adminToken = token;
      recoveryLoginBusy = true;
      renderEmailLogin();
      message('login-status', 'validatingAdmin');
      try {
        const result = await api('/api/admin/session', {method: 'POST', admin: true, body: {}});
        if (generation !== adminGeneration) return;
        if (!validAdminSession(result)) throw errorFor('adminEmailLoginUnavailable');
        adminToken = '';
        adminCookieSession = true;
        showAdminDashboard(generation);
      } catch (error) {
        if (error.stale || generation !== adminGeneration) return;
        adminToken = '';
        adminCookieSession = false;
        showError('login-status', error);
      } finally {
        if (generation === adminGeneration) { recoveryLoginBusy = false; renderEmailLogin(); }
      }
    });
    $('admin-session-retry').addEventListener('click', restoreAdminSession);
    $('logout-button').addEventListener('click', logout);
    $('refresh-button').addEventListener('click', () => refreshAdmin().catch(error => {
      if (!error.stale) showError('action-status', error);
    }));
    $('generate-button').addEventListener('click', async () => {
      $('generate-button').disabled = true; $('publish-button').disabled = true;
      message('action-status', 'previewGenerating');
      try {
        await api('/api/admin/preview', {method: 'POST', admin: true, body: {}});
        pollPreview();
      } catch (error) {
        if (error.stale) return;
        $('generate-button').disabled = false;
        showError('action-status', error);
      }
    });
    $('publish-button').addEventListener('click', async () => {
      $('publish-button').disabled = true;
      try {
        await api('/api/admin/publish', {method: 'POST', admin: true, body: {}});
        message('action-status', 'previewPublished');
      } catch (error) {
        if (!error.stale) showError('action-status', error);
      } finally { $('publish-button').disabled = false; }
    });
    $('send-button').addEventListener('click', async () => {
      $('send-button').disabled = true;
      try {
        await api('/api/admin/send', {method: 'POST', admin: true, body: {}});
        message('action-status', 'sendQueued');
        await refreshAdmin();
      } catch (error) {
        if (!error.stale) showError('action-status', error);
      } finally { $('send-button').disabled = false; }
    });
    let framed = false;
    try { framed = window.self !== window.top; } catch (error) { framed = true; }
    if (framed && $('admin-framed-notice')) {
      $('admin-framed-link').href = location.origin + '/admin';
      $('admin-framed-notice').hidden = false;
    }
    restoreAdminSession();
  }
  for (const toggle of document.querySelectorAll('[data-language-toggle]')) {
    toggle.addEventListener('click', () => setLanguage(language === 'zh' ? 'en' : 'zh', true));
  }
  // Day is the default for every visitor; Night applies only after the reader chooses it.
  function effectiveTheme() {
    return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }
  function paintThemeButtons() {
    const current = effectiveTheme();
    for (const button of document.querySelectorAll('[data-theme-choice]')) {
      button.setAttribute('aria-pressed', String(button.getAttribute('data-theme-choice') === current));
    }
  }
  function setTheme(choice) {
    if (choice !== 'light' && choice !== 'dark') return;
    document.documentElement.setAttribute('data-theme', choice);
    try { localStorage.setItem(THEME_KEY, choice); } catch { /* Optional preference only. */ }
    paintThemeButtons();
  }
  for (const button of document.querySelectorAll('[data-theme-choice]')) {
    button.addEventListener('click', () => setTheme(button.getAttribute('data-theme-choice')));
  }
  paintThemeButtons();
  setLanguage(preferredLanguage());
  if (document.body.dataset.page === 'archive') archivePage();
  else if (document.body.dataset.page === 'calendar') calendarPage();
  else if (document.body.dataset.page === 'admin') adminPage();
  else publicPage();
})();
