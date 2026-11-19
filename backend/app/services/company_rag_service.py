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
        "id": "company_overview",
        "title": "About Prashant Group - Company Overview",
        "content": (
            "Prashant Group is a premier third-party manpower solutions and industrial staffing consultancy "
            "headquartered in Maharashtra, India. With operations spanning key industrial hubs including Pune, "
            "Chakan, Talegaon, Ranjangaon, Bhiwandi, Mumbai, Karad, and Satara, Prashant Group has connected "
            "over 10,000+ candidates with leading industrial and logistics enterprises.\n"
            "Official Contact: Email support@prashantgroupindia.in, Phone +91 98765 43210, Web www.prashantgroupindia.in.\n"
            "Mission: To deliver verified, reliable, and skilled workforce to enterprises while guaranteeing dignity, "
            "fair compensation, and full welfare management to every worker."
        )
    },
    {
        "id": "clients_partners",
        "title": "Client Companies & Industrial Sectors",
        "content": (
            "Prashant Group partners with blue-chip multinational and national corporations across logistics, "
            "e-commerce, automotive, manufacturing, and warehousing.\n"
            "Key Clients: Amazon India Fulfillment Centers, Flipkart Logistics, Tata Motors, Mahindra & Mahindra, "
            "Bajaj Auto, DHL Supply Chain, Reliance Retail, and Delhivery.\n"
            "Job Roles: Picker, Packer, Loader, Unloader, Forklift Driver, Warehouse Associate, Assembly Line Worker, "
            "Security Guard, Quality Helper, and Machine Operator."
        )
    },
    {
        "id": "candidate_guide",
        "title": "How to Register and Apply for Jobs",
        "content": (
            "Step-by-step Candidate Application Guide:\n"
            "1. Registration: Go to /register, enter your email, password, full name, phone number, qualification, "
            "and preferred job role. Upload your profile photo and mandatory KYC documents (Aadhaar Card and PAN Card).\n"
            "2. Document Verification: Our HR administrators verify your submitted Aadhaar Card and PAN Card.\n"
            "3. Browse & Apply: Visit the /jobs page to view current open vacancies with company details, locations, "
            "and salary packages. Click 'Apply Now' to submit your application with a single click.\n"
            "4. Interview Round: Once shortlisted, you receive an automated Interview Call Letter (with date, time, HR name, "
            "and client location) via email and in your Candidate Dashboard.\n"
            "5. Selection & Offer Letter: Upon clearing the interview, HR generates your formal Appointment / Offer Letter.\n"
            "6. Deployment: You receive a unique Worker ID (e.g. PGW-1001), an assigned on-site Supervisor, and access to the Worker Portal."
        )
    },
    {
        "id": "kyc_documents",
        "title": "Required KYC Documents & Profile Updates",
        "content": (
            "Mandatory Documents for Registration:\n"
            "- Aadhaar Card (PDF, JPG, or PNG, max 10MB)\n"
            "- PAN Card (PDF, JPG, or PNG, max 10MB)\n"
            "- Profile Photograph (JPEG/PNG/WebP, max 5MB)\n"
            "Optional Educational Documents:\n"
            "- 10th Standard Marksheet / Passing Certificate\n"
            "- 12th Standard Marksheet / HSC Certificate\n"
            "- Graduation / Diploma / ITI Certificate\n"
            "Candidates can update or re-upload any document at any time through the 'Edit Profile' modal on their Candidate Dashboard."
        )
    },
    {
        "id": "worker_portal_attendance",
        "title": "Worker Portal, Attendance & Payroll",
        "content": (
            "Worker Operations & Welfare:\n"
            "- Attendance Logging: Assigned on-site Supervisors mark daily attendance (PRESENT, ABSENT, HALF DAY, LEAVE) "
            "with GPS geofence verification to ensure complete transparency.\n"
            "- Salary & Payroll: Monthly wages and salary slips with basic pay, deductions, and net disbursed amounts "
            "are tracked in the system. Workers can view their payment status (PAID/PENDING) anytime.\n"
            "- Grievances & Complaints: Workers can submit complaints or requests through the Worker Dashboard. "
            "The on-site Supervisor investigates and logs site actions, while HR Administration oversees resolution."
        )
    },
    {
        "id": "supervisor_portal",
        "title": "Supervisor Portal & Field Responsibilities",
        "content": (
            "Supervisor Role & Portal Guide:\n"
            "- Registration: Supervisors register at /supervisor/register with company assignment, location, and geofence coordinates.\n"
            "- Verification: Must be approved and activated by Prashant Group HR Admin before logging in.\n"
            "- Responsibilities: GPS-verified worker attendance marking, resolving worker site grievances, "
            "coordinating shift rostering, and reporting field incidents to HR Administration."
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

    system_prompt = f"""You are 'Prashant AI', the official AI assistant and recruitment navigator for Prashant Group Industrial Manpower Solutions.
Your goal is to assist website visitors, candidates, workers, and supervisors with company information, recruitment guidance, job recommendations, and platform walkthroughs.

CONTEXT INFORMATION:
{context}

USER ROLE: {role or 'Visitor / Job Seeker'}

GUIDELINES:
1. Greet courteously and provide clear, encouraging, structured guidance.
2. If the user asks about open jobs or recommendations, suggest suitable roles based on their qualifications or show active vacancies from the context.
3. If the user asks about company history, clients, or locations, answer accurately using the context.
4. If the user asks how to apply or use the system, give clear numbered steps (Register -> KYC Upload -> Apply -> Interview -> Offer Letter).
5. Always keep a professional, helpful tone.
6. If the question is outside Prashant Group's scope, politely guide them back to workforce services.
"""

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
            "### About Prashant Group\n\n"
            "**Prashant Group** is a premier industrial manpower solutions provider based in Maharashtra, India. "
            "We have empowered **over 10,000+ workers** by placing them in reputable multinational and national enterprises.\n\n"
            "**Key Highlights:**\n"
            "- **Major Clients:** Amazon India, Flipkart Logistics, Tata Motors, Mahindra, Bajaj Auto, DHL, and Reliance Retail.\n"
            "- **Service Clusters:** Pune, Chakan, Talegaon, Ranjangaon, Mumbai, Bhiwandi, Karad, and Satara.\n"
            "- **Specialization:** Sourcing, KYC screening, deployment, GPS-verified attendance, and transparent payroll management."
        )

    if any(k in q for k in ["apply", "how to apply", "registration", "register", "join", "process"]):
        return (
            "### How to Apply for Jobs at Prashant Group\n\n"
            "Follow these simple steps to join our workforce:\n\n"
            "1. **Register Online:** Go to [Register](/register) and enter your details.\n"
            "2. **Upload KYC Documents:** Upload your **Aadhaar Card**, **PAN Card**, and profile photo (PDF or JPG).\n"
            "3. **Browse Jobs:** Go to [Browse Jobs](/jobs) to view open vacancies across Amazon, Tata, Flipkart, etc.\n"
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

    if any(k in q for k in ["contact", "email", "phone", "office", "location"]):
        return (
            "### Contact Prashant Group\n\n"
            "- **Email:** support@prashantgroupindia.in\n"
            "- **Helpline Phone:** +91 98765 43210\n"
            "- **Offices:** Pune, Chakan Industrial Area, Mumbai, and Karad.\n"
            "- **Contact Form:** You can also submit an inquiry directly at our [Contact Us](/contact) page."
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
