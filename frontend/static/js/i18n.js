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

// Automatically apply saved language on DOM load
document.addEventListener('DOMContentLoaded', () => {
  const lang = getCurrentLanguage();
  applyTranslations(lang);
  updateLanguageToggleUI(lang);
});

