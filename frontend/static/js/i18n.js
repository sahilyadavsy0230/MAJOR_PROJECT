/**
 * Prashant Group Multilingual (i18n) Engine
 * Seamlessly toggles UI between English and Marathi (मराठी)
 * Preserves user preference in localStorage ('pg_lang')
 */

const PG_TRANSLATIONS = {
  en: {
    // Navigation
    "nav_home": "Home",
    "nav_about": "About Us",
    "nav_jobs": "Job Opportunities",
    "nav_clients": "Clients",
    "nav_contact": "Contact",
    "nav_signin": "Sign In",
    "nav_register": "Register",
    "nav_reg_candidate": "As Candidate / Worker",
    "nav_reg_supervisor": "As Supervisor",
    "nav_lang_switch": "मराठी",

    // Common
    "btn_submit": "Submit",
    "btn_cancel": "Cancel",
    "btn_back": "Go Back",
    "btn_download": "Download PDF",
    "btn_view": "View Details",
    "btn_logout": "Logout",
    "status_active": "Active",
    "status_pending": "Pending",
    "status_approved": "Approved",
    "status_rejected": "Rejected",
    "status_selected": "Selected",
    "status_deployed": "Deployed",

    // Login Page
    "login_welcome_back": "Welcome Back",
    "login_subtitle": "Sign in with your mobile number or email to access your portal.",
    "login_id_label": "Mobile Number or Email Address *",
    "login_id_placeholder": "10-digit mobile number or email address",
    "login_mobile_note": "Workers & candidates can sign in directly using 10-digit mobile number.",
    "login_pwd_label": "Password *",
    "login_forgot_pwd": "Forgot Password?",
    "login_btn": "Sign In to Portal",
    "login_new_candidate": "New candidate?",
    "login_create_acc": "Create Candidate Account",
    "login_supervisor_reg": "Supervisor Registration?",

    // Registration Page
    "reg_badge": "Job Seeker Portal",
    "reg_title": "Register as a Candidate",
    "reg_subtitle": "Complete your profile to apply for industrial jobs with verified client companies across Maharashtra.",
    "reg_sec1_title": "1. Personal Details",
    "reg_sec2_title": "2. Educational & Professional Profile",
    "reg_sec3_title": "3. Mandatory KYC Documents",
    "reg_sec4_title": "4. Educational Certificates (Optional)",
    "reg_fullname_label": "Full Name *",
    "reg_phone_label": "Mobile Number * (Mandatory for Login & SMS)",
    "reg_phone_placeholder": "10-digit mobile number",
    "reg_email_label": "Email Address (Optional)",
    "reg_email_placeholder": "name@gmail.com (Optional)",
    "reg_email_note": "If you do not have an email ID, you can leave this blank. All updates and notifications will be sent via SMS.",
    "reg_pwd_label": "Password * (At least 6 characters)",
    "reg_dob_label": "Date of Birth",
    "reg_age_label": "Age",
    "reg_gender_label": "Gender",
    "reg_gender_select": "Select Gender",
    "reg_gender_male": "Male",
    "reg_gender_female": "Female",
    "reg_gender_other": "Other",
    "reg_curr_addr_label": "Current Address",
    "reg_perm_addr_label": "Permanent Address",
    "reg_city_label": "City *",
    "reg_state_label": "State *",
    "reg_pincode_label": "PIN Code *",
    "reg_qual_label": "Highest Qualification",
    "reg_exp_label": "Work Experience (Years)",
    "reg_pref_job_label": "Preferred Job Role",
    "reg_pref_loc_label": "Preferred Location",
    "reg_exp_sal_label": "Expected Monthly Salary (₹)",
    "reg_pref_shift_label": "Preferred Shift",
    "reg_photo_label": "Passport-size Profile Photo * (Mandatory)",
    "reg_aadhaar_label": "Aadhaar Card (PDF / Image) * (Mandatory)",
    "reg_pan_label": "PAN Card (PDF / Image) * (Mandatory)",
    "reg_btn_submit": "Complete Registration & Upload Documents",

    // Dashboard
    "dash_my_attendance": "My Attendance",
    "dash_payroll": "Payroll & Salary Slips",
    "dash_complaints": "Raise Complaint / Help",
    "dash_my_profile": "My Profile",
    "dash_documents": "My KYC Documents",
    "dash_worker_id": "Worker ID",
    "dash_supervisor": "Supervisor",
    "dash_today_status": "Today's Status",
    "dash_checkin": "Check In",
    "dash_checkout": "Check Out",

    // Letters & SMS
    "letter_lang_label": "Letter Language",
    "letter_lang_en": "English (Corporate Format)",
    "letter_lang_mr": "मराठी (स्थानिक प्रादेशिक)",
    "btn_share_sms": "Send via SMS",
    "sms_sent_notice": "Letter and notification dispatched via SMS."
  },

  mr: {
    // Navigation
    "nav_home": "मुख्यपृष्ठ",
    "nav_about": "आमच्याबद्दल",
    "nav_jobs": "नोकरीच्या संधी",
    "nav_clients": "ग्राहक कंपन्या",
    "nav_contact": "संपर्क",
    "nav_signin": "लॉग इन",
    "nav_register": "नोंदणी",
    "nav_reg_candidate": "उमेदवार / कामगार नोंदणी",
    "nav_reg_supervisor": "पर्यवेक्षक नोंदणी",
    "nav_lang_switch": "English",

    // Common
    "btn_submit": "सादर करा",
    "btn_cancel": "रद्द करा",
    "btn_back": "मागे जा",
    "btn_download": "पीडीएफ डाउनलोड करा",
    "btn_view": "सविस्तर माहिती",
    "btn_logout": "बाहेर पडा (Logout)",
    "status_active": "सक्रिय (Active)",
    "status_pending": "प्रलंबित (Pending)",
    "status_approved": "मंजूर (Approved)",
    "status_rejected": "नाकारले (Rejected)",
    "status_selected": "निवड झाली (Selected)",
    "status_deployed": "कामावर रुजू (Deployed)",

    // Login Page
    "login_welcome_back": "आपले स्वागत आहे",
    "login_subtitle": "पोर्टलमध्ये प्रवेश करण्यासाठी आपला मोबाईल क्रमांक किंवा ईमेल पत्ता वापरा.",
    "login_id_label": "मोबाईल क्रमांक किंवा ईमेल पत्ता *",
    "login_id_placeholder": "१० अंकी मोबाईल नंबर किंवा ईमेल",
    "login_mobile_note": "कामगार आणि उमेदवार थेट त्यांच्या १०-अंकी मोबाईल क्रमांकाने लॉग इन करू शकतात.",
    "login_pwd_label": "पासवर्ड *",
    "login_forgot_pwd": "पासवर्ड विसरलात का?",
    "login_btn": "पोर्टलमध्ये प्रवेश करा (Sign In)",
    "login_new_candidate": "नवीन उमेदवार आहात का?",
    "login_create_acc": "नवीन उमेदवार नोंदणी करा",
    "login_supervisor_reg": "पर्यवेक्षक नोंदणीसाठी येथे क्लिक करा",

    // Registration Page
    "reg_badge": "नोकरी शोधक पोर्टल (Job Seeker Portal)",
    "reg_title": "उमेदवार नोंदणी करा",
    "reg_subtitle": "महाराष्ट्रातील नामांकित औद्योगिक कंपन्यांमध्ये नोकरी मिळवण्यासाठी आपले प्रोफाईल पूर्ण करा.",
    "reg_sec1_title": "१. वैयक्तिक माहिती",
    "reg_sec2_title": "२. शैक्षणिक व व्यावसायिक माहिती",
    "reg_sec3_title": "३. आवश्यक ओळखपत्रे (KYC)",
    "reg_sec4_title": "४. शैक्षणिक प्रमाणपत्रे (ऐच्छिक)",
    "reg_fullname_label": "पूर्ण नाव *",
    "reg_phone_label": "मोबाईल नंबर * (लॉगिन व व्हॉट्सॲपसाठी अनिवार्य)",
    "reg_phone_placeholder": "१० अंकी मोबाईल नंबर",
    "reg_email_label": "ईमेल पत्ता (ऐच्छिक / असल्यास भरावा)",
    "reg_email_placeholder": "उदा. name@gmail.com (ऐच्छिक)",
    "reg_email_note": "आपल्याकडे ईमेल नसल्यास ही जागा रिकामी ठेवू शकता. सर्व माहिती व नियुक्ती पत्रे आपल्या व्हॉट्सॲपवर पाठवली जातील.",
    "reg_pwd_label": "पासवर्ड * (किमान ६ अक्षरे/अंक)",
    "reg_dob_label": "जन्मतारीख",
    "reg_age_label": "वय",
    "reg_gender_label": "लिंग",
    "reg_gender_select": "लिंग निवडा",
    "reg_gender_male": "पुरुष",
    "reg_gender_female": "स्त्री",
    "reg_gender_other": "इतर",
    "reg_curr_addr_label": "सध्याचा पत्ता",
    "reg_perm_addr_label": "कायमचा पत्ता",
    "reg_city_label": "गाव / शहर *",
    "reg_state_label": "राज्य *",
    "reg_pincode_label": "पिन कोड *",
    "reg_qual_label": "शिक्षण (उदा. १० वी, १२ वी, ITI, पदवी)",
    "reg_exp_label": "कामाचा अनुभव (वर्षे)",
    "reg_pref_job_label": "अपेक्षित काम / पद",
    "reg_pref_loc_label": "कामाचे पसंतीचे ठिकाण (MIDC)",
    "reg_exp_sal_label": "अपेक्षित मासिक वेतन (₹)",
    "reg_pref_shift_label": "कामाची पसंतीची पाळी (Shift)",
    "reg_photo_label": "पासपोर्ट साईज फोटो * (अनिवार्य)",
    "reg_aadhaar_label": "आधार कार्ड (फोटो किंवा PDF) * (अनिवार्य)",
    "reg_pan_label": "पॅन कार्ड (फोटो किंवा PDF) * (अनिवार्य)",
    "reg_btn_submit": "नोंदणी पूर्ण करा व कागदपत्रे जोडा",

    // Dashboard
    "dash_my_attendance": "माझी हजेरी",
    "dash_payroll": "माझे वेतन / पगार स्लिप",
    "dash_complaints": "तक्रार नोंदवा / मदत",
    "dash_my_profile": "माझी माहिती",
    "dash_documents": "माझी कागदपत्रे",
    "dash_worker_id": "कामगार आयडी",
    "dash_supervisor": "मार्गदर्शक पर्यवेक्षक",
    "dash_today_status": "आजची हजेरी स्थिती",
    "dash_checkin": "हजेरी नोंदवा (Check In)",
    "dash_checkout": "काम संपले (Check Out)",

    // Letters & SMS
    "letter_lang_label": "पत्राची भाषा",
    "letter_lang_en": "English (इंग्रजी अधिकृत स्वरूप)",
    "letter_lang_mr": "मराठी (प्रादेशिक भाषा स्वरूप)",
    "btn_share_sms": "SMS द्वारे पाठवा",
    "sms_sent_notice": "मुलाखत / नियुक्ती पत्र उमेदवाराच्या मोबाईलवर SMS द्वारे पाठवले आहे."
  }
};

// Comprehensive phrase dictionary for full-website Marathi localization
const PG_FULL_PHRASE_MAP = {
  // Brand & Common UI
  "Prashant Group": "प्रशांत ग्रुप",
  "Prashant Group India": "प्रशांत ग्रुप इंडिया",
  "Workforce Portal": "कामगार पोर्टल",
  "Home": "मुख्यपृष्ठ",
  "About": "आमच्याबद्दल",
  "About Us": "आमच्याबद्दल",
  "Clients": "ग्राहक कंपन्या",
  "Our Clients": "आमचे ग्राहक",
  "Jobs": "नोकऱ्या",
  "Open Jobs": "उपलब्ध नोकऱ्या",
  "Browse Jobs": "नोकऱ्या पहा",
  "Browse Open Jobs": "उपलब्ध नोकऱ्या पहा",
  "Contact": "संपर्क",
  "Contact Us": "संपर्क साधा",
  "Sign In": "लॉगिन करा",
  "Sign Out": "लॉगआउट",
  "Logout": "लॉगआउट",
  "Register": "नोंदणी करा",
  "Apply Now": "आता अर्ज करा",
  "Submit Application": "अर्ज सादर करा",
  "Cancel": "रद्द करा",
  "Close": "बंद करा",
  "Save": "जतन करा",
  "Edit": "बदल करा",
  "Delete": "हटवा",
  "View": "पहा",
  "Download": "डाउनलोड",
  "Search": "शोधा",
  "Filter": "फिल्टर",
  "Actions": "कृती",
  "Status": "स्थिती",
  "Date": "तारीख",
  "Time": "वेळ",
  "Location": "ठिकाण",
  "Salary": "पगार",
  "Shift": "शिफ्ट",
  "Qualification": "शैक्षणिक पात्रता",
  "Experience": "अनुभव",
  "Company": "कंपनी",
  "Role": "पद",
  "Vacancies": "रिकाम्या जागा",

  // Hero & Public Pages
  "Industrial Manpower Solutions": "औद्योगिक मनुष्यबळ उपाययोजना",
  "Trusted Workforce Partner Across Maharashtra": "संपूर्ण महाराष्ट्रातील विश्वासू मनुष्यबळ भागीदार",
  "Get Started": "सुरुवात करा",
  "Find Your Next Job": "तुमची पुढील नोकरी शोधा",
  "Explore Opportunities": "संधी पहा",
  "Current Job Openings": "सध्याच्या नोकरीच्या संधी",
  "Available Positions": "उपलब्ध पदे",
  "No matching openings found": "जुळणाऱ्या नोकऱ्या सापडल्या नाहीत",
  "Apply for Job": "नोकरीसाठी अर्ज करा",
  "Send Message": "संदेश पाठवा",
  "Full Name": "पूर्ण नाव",
  "Mobile Number": "मोबाईल नंबर",
  "Email Address": "ईमेल पत्ता",
  "Subject": "विषय",
  "Message": "संदेश",

  // Auth & Registration
  "Welcome Back": "पुन्हा स्वागत आहे",
  "Sign in with your mobile number or email to access your portal.": "तुमच्या पोर्टलमध्ये प्रवेश करण्यासाठी मोबाईल नंबर किंवा ईमेलने लॉगिन करा.",
  "Mobile Number or Email Address *": "मोबाईल नंबर किंवा ईमेल पत्ता *",
  "Password *": "पासवर्ड *",
  "Forgot Password?": "पासवर्ड विसरलात?",
  "Sign In to Portal": "पोर्टलमध्ये लॉगिन करा",
  "New candidate?": "नवीन उमेदवार आहात?",
  "Create Candidate Account": "उमेदवार खाते तयार करा",
  "Supervisor Registration?": "पर्यवेक्षक नोंदणी?",
  "Click Here": "येथे क्लिक करा",
  "Quick Demo Sign In": "त्वरित डेमो लॉगिन",
  "Complete Registration & Upload Documents": "नोंदणी पूर्ण करा आणि कागदपत्रे अपलोड करा",
  "1. Personal Details": "१. वैयक्तिक माहिती",
  "2. Educational & Professional Profile": "२. शैक्षणिक व व्यावसायिक माहिती",
  "3. Mandatory KYC Documents": "३. अनिवार्य केवायसी (KYC) कागदपत्रे",
  "4. Educational Certificates (Optional)": "४. शैक्षणिक प्रमाणपत्रे (ऐच्छिक)",
  "Aadhaar Card": "आधार कार्ड",
  "PAN Card": "पॅन कार्ड",
  "Profile Photo": "प्रोफाइल फोटो",

  // Candidate & Worker Dashboards
  "Candidate Portal": "उमेदवार पोर्टल",
  "Worker Portal": "कामगार पोर्टल",
  "Supervisor Portal": "पर्यवेक्षक पोर्टल",
  "Admin Portal": "प्रशासक पोर्टल",
  "Overview": "आढावा",
  "My Profile": "माझी माहिती",
  "My Applications": "माझे अर्ज",
  "My KYC Documents": "माझी केवायसी कागदपत्रे",
  "My Attendance": "माझी हजेरी",
  "Payroll & Salary Slips": "पगार व वेतन पावती",
  "Raise Complaint / Help": "तक्रार नोंदवा / मदत",
  "Complaints": "तक्रारी",
  "Inquiries": "चौकशी",
  "Workers": "कामगार",
  "Candidates": "उमेदवार",
  "Supervisors": "पर्यवेक्षक",
  "Jobs & Applications": "नोकऱ्या व अर्ज",
  "Analytics": "विश्लेषण",
  "Chat with DB": "डेटाबेस चॅट (AI)",
  "No Applications Yet": "अद्याप कोणतेही अर्ज नाहीत",
  "Browse available jobs and submit your first application.": "उपलब्ध नोकऱ्या पहा आणि तुमचा पहिला अर्ज सादर करा.",
  "Interview Scheduled": "मुलाखत निश्चित झाली आहे",
  "Deployed as Worker": "कामगार म्हणून नियुक्ती झाली",
  "Previous Deployment Terminated": "मागील नियुक्ती समाप्त झाली",
  "Edit Profile": "माहिती बदला",
  "Worker ID": "कामगार आयडी",
  "Check In": "हजेरी नोंदवा (Check In)",
  "Check Out": "काम संपले (Check Out)",
  "Present": "उपस्थित",
  "Absent": "गैरहजर",
  "Verified": "पडताळणी पूर्ण",
  "Pending": "प्रलंबित",
  "Rejected": "नाकारले",
  "Approved": "मंजूर",
  "Selected": "निवडले",
  "Shortlisted": "मुलाखतीसाठी निवड",
  "Applied": "अर्ज केला",
  "APPLIED": "अर्ज केला",
  "SHORTLISTED": "मुलाखतीसाठी निवड",
  "INTERVIEW": "मुलाखत",
  "SELECTED": "निवडले",
  "REJECTED": "नाकारले",
  "VERIFIED": "पडताळणी पूर्ण",
  "PENDING": "प्रलंबित",
  "PAID": "पगार दिला",
  "PRESENT": "उपस्थित",
  "ABSENT": "गैरहजर",
  "OPEN": "प्रलंबित",
  "RESOLVED": "निराकरण झाले",

  // Admin & Modals
  "Back to Jobs": "नोकऱ्यांकडे परत जा",
  "Applications": "अर्ज",
  "All Statuses": "सर्व स्थिती",
  "Loading applications...": "अर्ज लोड होत आहेत...",
  "Schedule Interview": "मुलाखत निश्चित करा",
  "Deploy Candidate": "उमेदवाराची नियुक्ती करा",
  "Copy Message Text": "संदेश मजकूर कॉपी करा",
  "Open in Phone SMS App (Mobile Devices)": "मोबाईल SMS अ‍ॅपमध्ये उघडा",
  "Go to Workers Muster": "कामगार हजेरी यादीत जा",
  "Prashant AI Assistant": "प्रशांत AI सहाय्यक",
  "Ask me anything about Prashant Group...": "प्रशांत ग्रुपबद्दल काहीही विचारा..."
};

const _origTextMap = new WeakMap();
const _origPlaceholderMap = new WeakMap();
let _isTranslatingDom = false;
let _sortedPhraseKeys = null;

function _getSortedPhraseKeys() {
  if (!_sortedPhraseKeys) {
    _sortedPhraseKeys = Object.keys(PG_FULL_PHRASE_MAP).sort((a, b) => b.length - a.length);
  }
  return _sortedPhraseKeys;
}

function _translateFullTextToMarathi(text) {
  if (!text || !text.trim()) return text;
  const trimmed = text.trim();
  // Exact match
  if (PG_FULL_PHRASE_MAP[trimmed]) {
    return text.replace(trimmed, PG_FULL_PHRASE_MAP[trimmed]);
  }
  // Phrase-level replacement for mixed sentences
  let updated = text;
  const keys = _getSortedPhraseKeys();
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i];
    if (k.length < 4) continue;
    if (updated.includes(k)) {
      const escaped = k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      updated = updated.replace(new RegExp(`\\b${escaped}\\b`, 'g'), PG_FULL_PHRASE_MAP[k]);
    }
  }
  return updated;
}

/**
 * Walk entire DOM so the whole website translates to Marathi (not just data-i18n elements)
 */
function _applyFullDomTranslation(lang) {
  if (_isTranslatingDom || !document.body) return;
  _isTranslatingDom = true;
  try {
    const walker = document.createTreeWalker(
      document.body,
      NodeFilter.SHOW_TEXT,
      {
        acceptNode(node) {
          const parent = node.parentElement;
          if (!parent) return NodeFilter.FILTER_REJECT;
          const tag = parent.tagName;
          if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'NOSCRIPT' || tag === 'CODE' || tag === 'PRE' || tag === 'TEXTAREA') {
            return NodeFilter.FILTER_REJECT;
          }
          if (parent.closest('[data-i18n], .pg-current-lang-label, .pg-active-lang-badge')) {
            return NodeFilter.FILTER_REJECT;
          }
          if (!node.nodeValue || !node.nodeValue.trim()) {
            return NodeFilter.FILTER_REJECT;
          }
          return NodeFilter.FILTER_ACCEPT;
        }
      }
    );

    const nodes = [];
    let n;
    while ((n = walker.nextNode())) nodes.push(n);

    nodes.forEach(textNode => {
      if (!_origTextMap.has(textNode)) {
        _origTextMap.set(textNode, textNode.nodeValue);
      }
      const orig = _origTextMap.get(textNode);
      if (lang === 'mr') {
        const tr = _translateFullTextToMarathi(orig);
        if (tr !== textNode.nodeValue) textNode.nodeValue = tr;
      } else {
        if (textNode.nodeValue !== orig) textNode.nodeValue = orig;
      }
    });

    // Also translate all placeholders
    document.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(el => {
      if (el.hasAttribute('data-i18n-placeholder')) return;
      if (!_origPlaceholderMap.has(el)) {
        _origPlaceholderMap.set(el, el.placeholder);
      }
      const origPh = _origPlaceholderMap.get(el);
      el.placeholder = lang === 'mr' ? _translateFullTextToMarathi(origPh) : origPh;
    });
  } finally {
    _isTranslatingDom = false;
  }
}

/**
 * Get currently selected language. Defaults to English ('en') or saved 'pg_lang'.
 */
function getCurrentLanguage() {
  return localStorage.getItem('pg_lang') || 'en';
}

/**
 * Switch language and refresh translated elements on page
 */
function setLanguage(lang) {
  if (lang !== 'en' && lang !== 'mr') lang = 'en';
  localStorage.setItem('pg_lang', lang);
  applyTranslations(lang);
  updateLanguageToggleUI(lang);
}

function toggleLanguage() {
  const current = getCurrentLanguage();
  const next = current === 'en' ? 'mr' : 'en';
  setLanguage(next);
}

function t(key, fallback = '') {
  const lang = getCurrentLanguage();
  if (PG_TRANSLATIONS[lang] && PG_TRANSLATIONS[lang][key]) {
    return PG_TRANSLATIONS[lang][key];
  }
  if (PG_TRANSLATIONS['en'] && PG_TRANSLATIONS['en'][key]) {
    return PG_TRANSLATIONS['en'][key];
  }
  return fallback;
}

/**
 * Walk DOM and update text for elements with data-i18n, placeholder, or title attributes
 */
function applyTranslations(lang) {
  const dict = PG_TRANSLATIONS[lang] || PG_TRANSLATIONS['en'];

  // 1. Elements with data-i18n attribute
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) {
      if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        el.value = dict[key];
      } else {
        el.innerHTML = dict[key];
      }
    }
  });

  // 2. Elements with data-i18n-placeholder
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    const key = el.getAttribute('data-i18n-placeholder');
    if (dict[key]) {
      el.placeholder = dict[key];
    }
  });

  // 3. Elements with data-i18n-title
  document.querySelectorAll('[data-i18n-title]').forEach(el => {
    const key = el.getAttribute('data-i18n-title');
    if (dict[key]) {
      el.title = dict[key];
    }
  });

  // 4. Full-website DOM translation pass
  _applyFullDomTranslation(lang);

  // Dispatch custom event for page-specific listeners
  window.dispatchEvent(new CustomEvent('pg_language_changed', { detail: { language: lang } }));
}

function updateLanguageToggleUI(lang) {
  const btnLabels = document.querySelectorAll('.pg-current-lang-label');
  btnLabels.forEach(el => {
    el.textContent = lang === 'en' ? 'मराठी' : 'English';
  });

  const langBadges = document.querySelectorAll('.pg-active-lang-badge');
  langBadges.forEach(el => {
    el.textContent = lang === 'mr' ? 'मराठी' : 'EN';
  });
}

// Automatically apply saved language on DOM load & observe dynamic API-rendered content
document.addEventListener('DOMContentLoaded', () => {
  const lang = getCurrentLanguage();
  applyTranslations(lang);
  updateLanguageToggleUI(lang);

  let debounceTimer = null;
  const observer = new MutationObserver(() => {
    if (_isTranslatingDom || getCurrentLanguage() !== 'mr') return;
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      _applyFullDomTranslation('mr');
    }, 120);
  });
  observer.observe(document.body, { childList: true, subtree: true });
});

