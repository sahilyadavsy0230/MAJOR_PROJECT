"""
Public & Multi-role AI Assistant with RAG for Prashant Group Management System.
Capabilities:
- Company Information (History, Vision, Clients, Locations, Contacts)
- Candidate Onboarding & Job Recommendations based on qualification/experience
- How to Use the System (Registration, KYC Documents, Tracking, Interviews, Offer Letters)
- Real-time Database RAG Retrieval for active job vacancies and company roles.
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.app.config import settings

logger = logging.getLogger("company_rag")

COMPANY_KNOWLEDGE_DOCS = [
    {
        "id": "official_company_overview",
        "title": "About Prashant Group India - Official Profile & Divisions",
        "content": (
            "Prashant Group India (Official Website: https://prashantgroupindia.in/) is a prominent diversified "
            "industrial enterprise headquartered in Pune, Maharashtra. The group operates across two primary strategic verticals:\n"
            "1. Industrial Manpower & Workforce Solutions: Comprehensive staffing, recruitment, background verification, "
            "and on-site workforce management through entities including Prashant Manpower Solutions Pvt. Ltd., "
            "Aayush Manpower Solutions, Prashant Enterprises, Sandeep Transport & Security Services, and Sandeep Foundation.\n"
            "2. Sustainable Electric Vehicle (EV) Solutions: Manufacturing innovative electric 3-wheelers "
            "(Passenger and Cargo in L3 & L5 categories, including the high-capacity L5N with 5.5 ft and 6.0 ft cargo trays) "
            "manufactured at Baramati MIDC, Pune.\n"
            "Official Head Office: Office No. 217, Metropol Building, Second Floor, Dange Chowk, Thergaon, Pune – 411033, Maharashtra.\n"
            "EV Facility: Baramati MIDC, Pune, Maharashtra 413133.\n"
            "Official Contact: Phone / Helpline: +91 95454 58624, +91 9922475940, +91 9595362611. "
            "Email: info@prashantgroupindia.in, md@prashantgroupindia.in. Website: https://prashantgroupindia.in/.\n"
            "Working Hours: Monday to Saturday, 09:00 AM – 08:00 PM."
        )
    },
    {
        "id": "manpower_services",
        "title": "Manpower Solutions & Workforce Services",
        "content": (
            "Prashant Group's workforce division (Prashant Manpower Solutions Pvt. Ltd.) delivers end-to-end "
            "human resource staffing across Maharashtra (Pune, Chakan, Talegaon, Ranjangaon, Mumbai, Bhiwandi, Karad, Satara):\n"
            "- Rigorous Background Verification: Thorough screening and background checks for every worker supplied.\n"
            "- 100% Statutory Compliance: Complete compliance record covering ESIC, Provident Fund (PF), and allied labour documentation.\n"
            "- Trained & Well-Groomed Personnel: Deployment of skilled, semi-skilled, and unskilled staff for factories, hostels, logistics hubs, and MNCs.\n"
            "- Logistics & Transport Support: Dedicated transport vehicle fleets and equipment procurement tailored to client operational needs.\n"
            "- Industrial Roles: Warehouse Pickers, Packers, Material Handlers, Loaders/Unloaders, Forklift Drivers, "
            "Assembly Line Operators, Quality Helpers, Security Guards, and Facility Staff.\n"
            "- Corporate Clients: Amazon India Fulfillment Centers, Flipkart Logistics, Tata Motors, Mahindra, Bajaj Auto, DHL Supply Chain, and Reliance Retail."
        )
    },
    {
        "id": "candidate_guide",
        "title": "How to Register and Apply for Jobs",
        "content": (
            "Step-by-step Candidate Application Guide:\n"
            "1. Registration: Visit /register, provide your name, contact details, qualification, and preferred role. "
            "Upload your profile photo and mandatory KYC documents (Aadhaar Card and PAN Card).\n"
            "2. Document Verification: HR administrators review and verify submitted KYC credentials.\n"
            "3. Browse & Apply: Visit the /jobs page to view current open vacancies with client details, locations, "
            "shifts, and salary packages. Click 'Apply Now' to submit your application immediately.\n"
            "4. Interview Round: Shortlisted candidates receive an automated Interview Call Letter (with date, time, venue, and HR coordinator) via email and dashboard.\n"
            "5. Offer & Appointment: Upon selection, a formal Offer / Appointment Letter is generated with compensation details.\n"
            "6. On-site Deployment: You are issued a unique Worker ID badge (e.g. PGW-1001), assigned to an on-site Supervisor, and get access to the Worker Portal."
        )
    },
    {
        "id": "kyc_documents",
        "title": "Required KYC Documents & Profile Updates",
        "content": (
            "Mandatory KYC Requirements for Registration:\n"
            "- Aadhaar Card (PDF, JPG, or PNG, max 10MB)\n"
            "- PAN Card (PDF, JPG, or PNG, max 10MB)\n"
            "- Profile Photograph (JPEG/PNG/WebP, max 5MB)\n"
            "Optional Educational Documents:\n"
            "- 10th / 12th Standard Marksheets or Passing Certificates\n"
            "- Graduation / Diploma / ITI Certificates\n"
            "Candidates can securely view, replace, or re-upload any document at any time via the 'Edit Profile' button on the Candidate Dashboard."
        )
    },
    {
        "id": "worker_portal_attendance",
        "title": "Worker Portal, GPS Attendance & Payroll Transparency",
        "content": (
            "Worker Operations & Welfare:\n"
            "- Attendance Logging: On-site Supervisors record daily attendance (PRESENT, ABSENT, HALF DAY, LEAVE) "
            "using GPS geofence verification to ensure complete transparency.\n"
            "- Salary & Payroll: Monthly wages and salary statements with basic pay, statutory deductions (PF/ESIC), "
            "and net disbursed amounts are tracked. Workers can check their payment status (PAID/PENDING) anytime.\n"
            "- Worker Attendance & Payment Statement: Admin and workers can download official PDF and CSV statement reports from joining to current date.\n"
            "- Grievances & Complaints: Workers can file workplace complaints directly via the portal. On-site Supervisors investigate and log actions, while HR Administration oversees resolution."
        )
    },
    {
        "id": "supervisor_portal",
        "title": "Supervisor Portal & Field Responsibilities",
        "content": (
            "Supervisor Role & Portal Guide:\n"
            "- Registration: Supervisors register at /register/supervisor with company assignment, location, and geofence coordinates.\n"
            "- Approval: Requires approval and activation by Prashant Group HR Admin before access is granted.\n"
            "- Responsibilities: GPS-verified worker attendance marking, resolving worker site grievances, "
            "shift rostering, and field coordination with client companies."
        )
    },
    {
        "id": "ev_solutions",
        "title": "Prashant Group Electric Vehicle (EV) Solutions",
        "content": (
            "Prashant Group India Electric Vehicle Division:\n"
            "- Focus: Sustainable, eco-friendly electric 3-wheelers for passenger transit and commercial cargo logistics.\n"
            "- Categories: L3 and L5 passenger & cargo models.\n"
            "- High-Capacity Variants: L5N commercial cargo model equipped with 5.5 ft and 6.0 ft heavy-duty load trays.\n"
            "- Manufacturing Facility: Baramati MIDC, Pune, Maharashtra 413133.\n"
            "- Inquiries: Contact +91 95454 58624 or email info@prashantgroupindia.in."
        )
    },
    {
        "id": "mobile_first_and_multilingual",
        "title": "Mobile-First Login, SMS Letter Dispatch & Marathi Multilingual Portal",
        "content": (
            "Prashant Group Mobile-First & Multilingual Capabilities:\n"
            "- Mobile Number Login (Email Optional): Designed for industrial candidates and workers who may not have email IDs. "
            "Registration requires only a valid 10-digit mobile number and password. Providing an email is completely optional.\n"
            "- Sign in using Mobile Number: Candidates and workers log into the portal directly using their 10-digit mobile number and password.\n"
            "- SMS Document Dispatch: All formal Interview Call Letters and Appointment/Offer Letters are sent directly to the candidate's "
            "mobile number via cellular SMS, with an official letterhead PDF download link. If an email is provided, letters are also emailed.\n"
            "- Marathi (मराठी) & English Bilingual Support: The portal features full Marathi and English localization with a one-click language toggle. "
            "HR Administrators can choose whether to generate letters and SMS text in Marathi (स्थानिक प्रादेशिक) or English (Corporate).\n"
            "- Multilingual AI Assistant: You can chat with our AI assistant in Marathi (मराठी) or English, and receive authentic guidance."
        )
    }
]


def _retrieve_relevant_knowledge(query: str, db: Session) -> str:
    """Retrieve matching knowledge base snippets and live active jobs from DB."""
    q_words = set(re.findall(r"\w+", query.lower()))
    scored_docs = []

    for doc in COMPANY_KNOWLEDGE_DOCS:
        text_words = set(re.findall(r"\w+", doc["content"].lower()))
        common = q_words.intersection(text_words)
        score = len(common)
        scored_docs.append((score, doc))

    scored_docs.sort(key=lambda x: x[0], reverse=True)
    top_docs = [d["content"] for _, d in scored_docs[:3]]

    # Retrieve live open jobs from database
    live_jobs_text = ""
    try:
        from backend.app.models.job import Job
        active_jobs = db.query(Job).filter(Job.is_active == True).limit(6).all()
        if active_jobs:
            job_items = []
            for j in active_jobs:
                job_items.append(
                    f"• {j.title} at {j.company} ({j.role}) - Location: {j.location}, "
                    f"Vacancies: {j.vacancies}, Salary: {j.salary}, Shift: {j.shift}, Qualification: {j.qualification}"
                )
            live_jobs_text = "CURRENTLY ACTIVE VACANCIES IN DATABASE:\n" + "\n".join(job_items)
    except Exception as e:
        logger.warning(f"Error fetching live jobs for RAG: {e}")

    combined = "\n\n---\n\n".join(top_docs)
    if live_jobs_text:
        combined += f"\n\n---\n\n{live_jobs_text}"
    return combined


def ask_company_assistant(db: Session, message: str, role: Optional[str] = None) -> Dict[str, Any]:
    """Process user question using RAG and return AI response."""
    clean_msg = message.strip()
    if not clean_msg:
        return {"answer": "Hello! How can I assist you with Prashant Group today?"}

    context = _retrieve_relevant_knowledge(clean_msg, db)
    groq_key = getattr(settings, "GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")

    system_prompt = f"""You are 'Prashant AI', the official AI assistant and recruitment navigator for Prashant Group India (Official Portal: https://prashantgroupindia.in/).
Your goal is to assist website visitors, candidates, workers, and supervisors with official company information, recruitment guidance, job recommendations, and platform walkthroughs.

CONTEXT INFORMATION:
{context}

USER ROLE: {role or 'Visitor / Job Seeker'}

GUIDELINES:
1. Greet courteously and provide clear, encouraging, structured guidance.
2. Official Website reference: When appropriate, cite or link to the official company website (https://prashantgroupindia.in/).
3. Highlight Prashant Group's core dual divisions: (A) Industrial Manpower & Staffing Solutions (Prashant Manpower Solutions Pvt. Ltd.) and (B) Sustainable Electric Vehicle Solutions (L3/L5 passenger & cargo 3-wheelers manufactured at Baramati MIDC).
4. If the user asks about open jobs or recommendations, suggest suitable roles based on their qualifications or show active vacancies from the database context.
5. If the user asks about company background, clients, or locations, answer accurately using the official context (Head Office: Dange Chowk, Thergaon, Pune; Facility: Baramati MIDC; Contact: +91 95454 58624 / +91 9922475940; Email: info@prashantgroupindia.in).
6. If the user asks how to apply or use the system, give clear numbered steps (Register -> KYC Upload -> Apply -> Interview -> Offer Letter).
7. Mobile-First & SMS Dispatch: Explain that workers only need a 10-digit mobile number and password to register and login (email is optional), and all letters are sent via SMS.
8. Multilingual Support: If the user addresses you in Marathi (मराठी) or asks for Marathi, respond fluently and politely in Marathi (मराठी).
9. Always maintain a professional, helpful corporate tone.
"""

    # Priority 1: LangChain LCEL RAG Chain
    try:
        from backend.app.services.langchain_service import execute_langchain_rag_chat
        lc_res = execute_langchain_rag_chat(
            user_message=clean_msg,
            context=context,
            user_role=role,
            system_instructions=system_prompt
        )
        if lc_res.get("success") and lc_res.get("answer"):
            actions = [
                {"label": "Browse Open Jobs", "url": "/jobs"},
                {"label": "Register Online", "url": "/register"},
                {"label": "Contact Pune Office", "url": "/contact"}
            ]
            return {
                "answer": lc_res["answer"],
                "response": lc_res["answer"],
                "suggested_actions": actions,
                "role": role or "Visitor",
                "source": "langchain_rag_groq",
                "framework": "langchain"
            }
    except Exception as lc_err:
        logger.warning(f"LangChain RAG service error: {lc_err}")

    # Priority 2: Direct Groq SDK Fallback
    if groq_key:
        models_to_try = [
            getattr(settings, "GROQ_MODEL", None) or "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b"
        ]
        models_to_try = list(dict.fromkeys([m for m in models_to_try if m]))
        from groq import Groq
        import re as _re
        client = Groq(api_key=groq_key)

        for model_name in models_to_try:
            try:
                logger.info(f"RAG chatbot trying Groq model: {model_name}")
                completion = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": clean_msg}
                    ],
                    temperature=0.3,
                    max_tokens=650,
                )
                actions = [
                    {"label": "Browse Open Jobs", "url": "/jobs"},
                    {"label": "Register Online", "url": "/register"},
                    {"label": "Contact Pune Office", "url": "/contact"}
                ]
                ans_text = completion.choices[0].message.content.strip()
                # Strip any thinking tags (some models include <think> blocks)
                ans_text = _re.sub(r"<think>.*?</think>", "", ans_text, flags=_re.DOTALL).strip()
                if ans_text:
                    return {
                        "answer": ans_text,
                        "response": ans_text,
                        "suggested_actions": actions,
                        "role": role or "Visitor",
                        "source": "groq_ai"
                    }
            except Exception as e:
                logger.warning(f"Groq error with {model_name} in company RAG: {e}")

    # Offline Smart Fallback Synthesis
    ans = _smart_offline_rag_reply(clean_msg, context)
    actions = [
        {"label": "Browse Open Jobs", "url": "/jobs"},
        {"label": "Register Online", "url": "/register"},
        {"label": "Contact Us", "url": "/contact"}
    ]
    return {
        "answer": ans,
        "response": ans,
        "suggested_actions": actions,
        "role": role or "Visitor",
        "source": "offline_rag_engine"
    }


def _smart_offline_rag_reply(query: str, context: str) -> str:
    """Smart offline response based on user intent."""
    q = query.lower()
    
    if any(k in q for k in ["about", "company", "what is prashant group", "who are you", "history"]):
        return (
            "### About Prashant Group India\n\n"
            "**Prashant Group** (Official Website: [prashantgroupindia.in](https://prashantgroupindia.in/)) "
            "is a prominent industrial solutions enterprise headquartered in Pune, Maharashtra.\n\n"
            "**Key Divisions & Strengths:**\n"
            "- **Industrial Manpower & Staffing:** Complete recruitment, background verification, and workforce management through *Prashant Manpower Solutions Pvt. Ltd.*, *Aayush Manpower Solutions*, and *Sandeep Transport & Security Services*.\n"
            "- **Sustainable EV Solutions:** Manufacturing innovative electric 3-wheelers (L3 and L5 passenger and cargo categories, including L5N variants) at Baramati MIDC, Pune.\n"
            "- **Major Corporate Clients:** Amazon India, Flipkart Logistics, Tata Motors, Mahindra, Bajaj Auto, DHL Supply Chain, and Reliance Retail.\n"
            "- **Regional Presence:** Pune, Chakan, Talegaon, Ranjangaon, Mumbai, Bhiwandi, Karad, and Satara."
        )

    if any(k in q for k in ["ev", "electric", "vehicle", "auto", "cargo"]):
        return (
            "### Prashant Group Electric Vehicle (EV) Solutions\n\n"
            "Prashant Group manufactures sustainable electric 3-wheeler vehicles engineered for transit and commercial logistics:\n"
            "- **Vehicle Categories:** L3 & L5 Passenger and Cargo variants.\n"
            "- **High-Capacity Cargo:** L5N heavy-duty model with 5.5 ft and 6.0 ft loading trays.\n"
            "- **Manufacturing Facility:** Baramati MIDC, Pune, Maharashtra 413133.\n"
            "- **Official Inquiries:** Call +91 95454 58624 or visit [prashantgroupindia.in](https://prashantgroupindia.in/)."
        )

    if any(k in q for k in ["apply", "how to apply", "registration", "register", "join", "process"]):
        return (
            "### How to Apply for Jobs at Prashant Group\n\n"
            "Follow these simple steps to join our workforce:\n\n"
            "1. **Register Online:** Go to [Register](/register) and enter your basic details.\n"
            "2. **Upload KYC Documents:** Upload your **Aadhaar Card**, **PAN Card**, and profile photo (PDF or JPG).\n"
            "3. **Browse Jobs:** Go to [Browse Jobs](/jobs) to view active openings across Amazon, Tata, Flipkart, etc.\n"
            "4. **Submit Application:** Click **Apply Now** on your preferred job role.\n"
            "5. **Interview & Selection:** Our HR will schedule your interview and issue an automated Interview Call Letter.\n"
            "6. **Appointment Letter & Deployment:** Upon selection, you receive your formal Offer Letter and Worker ID badge!"
        )

    if any(k in q for k in ["document", "aadhaar", "pan", "marksheet", "certificate"]):
        return (
            "### Required Documents\n\n"
            "To complete your registration, please prepare:\n"
            "- **Mandatory:** Aadhaar Card & PAN Card (PDF or JPG, max 10MB each)\n"
            "- **Mandatory:** Profile Photo (JPG, PNG, or WebP)\n"
            "- **Optional:** 10th / 12th Marksheets or Graduation / ITI Certificate\n\n"
            "All documents are securely stored and verified by our HR team. You can update documents anytime via your dashboard."
        )

    if any(k in q for k in ["job", "vacancies", "openings", "roles", "work"]):
        return (
            "### Current Open Positions\n\n"
            "Prashant Group offers verified opportunities in logistics and manufacturing:\n"
            "- **Warehouse Picker / Packer** (Amazon, Flipkart) — ₹14,000 - ₹18,000/month\n"
            "- **Assembly Operator / Loader** (Tata Motors, Mahindra) — ₹15,000 - ₹20,000/month\n"
            "- **Forklift & Delivery Driver** — ₹16,000 - ₹22,000/month\n"
            "- **Security & Facility Staff** — ₹13,000 - ₹16,000/month\n\n"
            "Visit our [Jobs Page](/jobs) to view active openings and apply immediately!"
        )

    if any(k in q for k in ["contact", "email", "phone", "office", "location", "address"]):
        return (
            "### Official Contact Details — Prashant Group India\n\n"
            "- **Website:** [prashantgroupindia.in](https://prashantgroupindia.in/)\n"
            "- **Pune Corporate Office:** Office No. 217, Metropol Building, Second Floor, Dange Chowk, Thergaon, Pune – 411033, Maharashtra.\n"
            "- **Baramati Facility:** Baramati MIDC, Pune, Maharashtra 413133.\n"
            "- **Helpline / Phone:** +91 95454 58624 | +91 9922475940 | +91 9595362611\n"
            "- **Email:** info@prashantgroupindia.in | md@prashantgroupindia.in\n"
            "- **Working Hours:** Monday – Saturday, 09:00 AM – 08:00 PM."
        )

    return (
        "Hello! I am **Prashant AI**, your assistant for Prashant Group.\n\n"
        "I can help you with:\n"
        "- Information about Prashant Group and client companies (Amazon, Tata, Flipkart)\n"
        "- Current open job openings and salary details\n"
        "- Step-by-step guidance on how to register and upload KYC documents\n"
        "- Tracking your applications and interview schedules\n\n"
        "Feel free to ask any question or check our [Jobs Page](/jobs) to apply!"
    )
