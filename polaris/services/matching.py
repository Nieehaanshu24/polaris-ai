import re
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("polaris.services.matching")

DIMENSION_KEYWORDS = {
    # Newly added role dimension keys
    "caching_messaging": ["cache", "redis", "memcached", "kafka", "rabbitmq", "activemq", "caching", "message queue", "messaging"],
    "react_ecosystem": ["react", "next.js", "redux", "zustand", "hooks", "context api", "react native", "react router"],
    "database_design": ["database design", "schema design", "data modeling", "normalization", "nosql", "rdbms", "indexing"],
    "internal_developer_platforms": ["internal developer platform", "backstage", "developer portal", "platform tooling", "idp", "self-service portal"],
    "rag_systems": ["rag", "vector database", "pinecone", "chroma", "pgvector", "milvus", "qdrant", "retrieval augmented generation", "embeddings", "semantic search"],
    "prompt_engineering": ["prompt engineering", "few-shot", "chain of thought", "system prompts", "prompt templates"],
    "agentic_workflows": ["agentic", "agents", "langgraph", "crewai", "autogen", "tool calling", "function calling", "multi-agent"],
    "statistical_analysis": ["statistics", "statistical analysis", "hypothesis testing", "confidence interval", "p-value", "regression", "anova", "probability"],
    "data_visualization": ["data visualization", "tableau", "power bi", "matplotlib", "seaborn", "chart", "charts", "graph", "graphs", "dashboard", "dashboards"],
    "requirements_sourcing": ["requirements", "user stories", "use cases", "functional specs", "prd", "wireframes", "elicitation"],
    "process_optimization": ["process optimization", "bpmn", "workflow optimization", "six sigma", "process improvement", "lean", "automation"],
    "account_management": ["account management", "nrr", "grr", "churn", "retention", "renewals", "portfolio", "satisfaction", "upsell"],
    "onboarding_adoption": ["onboarding", "adoption", "customer success", "time to value", "enablement", "training", "customer journey"],
    "up_selling": ["upsell", "up-selling", "cross-sell", "expansion", "growth", "revenue", "renewals"],
    "customer_metrics": ["nps", "csat", "customer health", "churn rate", "customer satisfaction", "usage metrics", "adoption rate"],
    "team_management": ["team management", "people management", "one-on-ones", "hiring", "mentoring", "performance management", "coaching", "org design"],
    "delivery_scale": ["delivery", "scale", "dora metrics", "large-scale", "enterprise systems", "program management", "release management"],
    "typescript": ["typescript", "tsconfig", "type safety", "strongly typed", "generics", "ts-node"],

    "ml_data_science": ["machine learning", "data science", "pytorch", "tensorflow", "scikit-learn", "xgboost", "regression", "time series", "anomaly detection"],
    "genai_llm": ["generative ai", "llm", "gpt", "llama", "claude", "rag", "vector database", "langchain", "llamaindex", "embeddings", "prompt engineering"],
    "mlops": ["mlops", "mlflow", "wandb", "weights & biases", "model deployment", "model monitoring", "dvc", "bentoml"],
    "cloud_platforms": ["aws", "gcp", "azure", "cloud", "amazon web services", "google cloud", "s3", "ec2"],
    "consulting_stakeholder": ["consulting", "stakeholder", "client", "business", "pre-sales", "proposal", "executive", "communication"],
    "data_engineering": ["data engineering", "sql", "spark", "databricks", "etl", "elt", "dbt", "data pipeline", "airflow"],
    "culture_fit": ["collaborate", "team", "mentor", "agile", "scrum", "communication", "contribute"],
    "leadership_potential": ["lead", "led", "manage", "manager", "director", "head", "owned", "architecture", "architect"],
    "coding_fundamentals": ["algorithms", "data structures", "python", "java", "golang", "c++", "rust", "oop", "functional programming"],
    "system_design": ["system design", "distributed systems", "microservices", "api design", "scalability", "load balancing", "caching"],
    "backend_development": ["backend", "rest api", "graphql", "database", "postgresql", "mysql", "mongodb", "redis", "kafka", "rabbitmq"],
    "frontend_development": ["frontend", "react", "next.js", "angular", "vue", "typescript", "html", "css", "tailwind", "responsive"],
    "devops_cicd": ["devops", "ci/cd", "ci-cd", "docker", "kubernetes", "k8s", "jenkins", "github actions", "gitlab ci", "terraform", "ansible"],
    "testing_quality": ["testing", "unit test", "integration test", "jest", "cypress", "playwright", "qa", "code review", "quality assurance"],
    "problem_solving": ["problem solving", "optimization", "performance tuning", "debugging", "profiling", "refactoring"],
    "product_strategy": ["product strategy", "roadmap", "okrs", "kpif", "market research", "metrics", "product vision", "metrics definition"],
    "stakeholder_management": ["stakeholder management", "cross-functional", "alignment", "influence", "negotiation", "collaboration"],
    "data_analytics": ["data analytics", "analytics", "a/b testing", "google analytics", "amplitude", "mixpanel", "funnel analysis"],
    "technical_fluency": ["technical specs", "prd", "api spec", "system constraints", "architecture", "developers"],
    "user_research": ["user research", "interviews", "surveys", "usability testing", "personas", "jtbd", "jobs to be done"],
    "agile_delivery": ["agile", "scrum", "sprint planning", "backlog grooming", "product owner", "jira", "confluence"],
    "pipeline_development": ["etl", "elt", "data pipeline", "airflow", "prefect", "dagster", "spark", "hadoop", "glue"],
    "data_warehousing": ["data warehouse", "snowflake", "bigquery", "redshift", "dimensional modeling", "star schema", "data lake"],
    "cloud_data_platforms": ["aws glue", "emr", "athena", "azure data factory", "synapse", "gcp dataflow", "bigtable"],
    "sql_query_optimization": ["sql optimization", "query tuning", "indexing", "joins", "window functions", "stored procedures"],
    "streaming_realtime": ["streaming", "real-time", "kafka", "kinesis", "flink", "spark streaming", "event-driven"],
    "data_quality": ["data quality", "great expectations", "data contracts", "lineage", "sla monitoring", "data governance"],
    "orchestration": ["airflow", "prefect", "dagster", "orchestrator", "dag"],
    "model_development": ["model development", "training", "evaluation", "hyperparameter", "validation", "accuracy", "loss"],
    "mlops_deployment": ["model serving", "fastapi", "flask", "torchserve", "triton", "docker", "kfserving"],
    "deep_learning": ["deep learning", "neural network", "transformers", "cnn", "rnn", "fine-tuning", "bert", "resnet"],
    "feature_engineering": ["feature engineering", "feature store", "feast", "embeddings", "preprocessing", "normalization"],
    "cloud_ml_platforms": ["sagemaker", "vertex ai", "azure ml", "databricks ml"],
    "software_engineering": ["clean code", "design patterns", "git", "containers", "testing", "pep8"],
    "experimentation": ["experimentation", "hypothesis", "a/b test", "tracking", "mlflow", "wandb"],
    "css_design_systems": ["css", "design system", "component library", "material ui", "tailwind css", "bootstrap", "sass"],
    "performance": ["web vitals", "lazy loading", "bundle optimization", "lighthouse", "profiling", "memoization"],
    "accessibility": ["accessibility", "a11y", "wcag", "aria", "semantic html", "screen reader"],
    "build_tooling": ["webpack", "vite", "rollup", "babel", "package manager", "npm", "yarn", "pnpm"],
    "kubernetes_containers": ["kubernetes", "docker", "helm", "containerization", "istio", "envoy", "pods"],
    "cicd_automation": ["ci/cd", "automation", "github actions", "gitlab", "argocd", "gitops", "pipelines"],
    "cloud_infrastructure": ["aws", "gcp", "azure", "multi-region", "cost optimization", "finops", "vpc", "iam"],
    "infrastructure_as_code": ["terraform", "pulumi", "cloudformation", "ansible", "iac", "terragrunt"],
    "monitoring_observability": ["monitoring", "observability", "prometheus", "grafana", "datadog", "new relic", "jaeger", "opentelemetry"],
    "security": ["security", "rbac", "vault", "secrets management", "encryption", "iam", "compliance", "vuln"],
    "scripting": ["python", "bash", "shell", "go", "powershell", "automation"],
    "revenue_track_record": ["quota", "arr", "close rate", "deal size", "sales targets", "sales pipeline", "shipped revenue"],
    "enterprise_sales": ["enterprise sales", "gtm", "enterprise accounts", "sales cycles", "c-suite", "executives"],
    "pipeline_management": ["sales pipeline", "lead generation", "salesforce", "hubspot", "conversion", "sales forecast"],
    "product_knowledge": ["product demo", "objection handling", "technical sales", "solution consulting"],
    "negotiation_closing": ["negotiation", "closing", "discount discipline", "contract", "signing", "displacement"],
    "crm_tools": ["crm", "salesforce", "hubspot", "outreach", "gong.io", "zoominfo"],
    "team_collaboration": ["teamwork", "alignment", "cross-functional", "revenue operations", "sales enablement"],
    "ux_research": ["ux research", "user interviews", "usability testing", "card sorting", "surveys", "synthesis"],
    "interaction_design": ["interaction design", "user flows", "wireframes", "information architecture", "micro-interactions"],
    "visual_design": ["visual design", "ui design", "typography", "color palette", "layout", "figma", "polish"],
    "prototyping": ["prototype", "figma prototype", "framer", "interactive mockup", "click-through"],
    "design_systems": ["design system", "pattern library", "component documentation", "tokens", "storybook"],
    "cross_functional": ["product manager", "engineers", "design review", "developer handoff", "trade-offs"],
    "data_informed": ["analytics", "conversion rate", "user metrics", "ab testing", "quantitative"],
    "financial_modeling": ["financial modeling", "dcf", "lbo", "discounted cash flow", "sensitivity", "projections", "three-statement"],
    "fp_and_a": ["fp&a", "budgeting", "forecasting", "variance analysis", "rolling forecast"],
    "reporting": ["board deck", "management reporting", "financial statement", "kpis"],
    "business_acumen": ["unit economics", "saas metrics", "cac", "ltv", "churn", "margin", "ebitda"],
    "tools_proficiency": ["excel", "google sheets", "power bi", "tableau", "netsuite", "sap", "erp"],
    "attention_to_detail": ["audit trail", "formula verification", "error checking", "precision"],
    "demand_generation": ["demand generation", "lead generation", "inbound", "outbound", "mql", "sql", "funnel"],
    "content_strategy": ["content strategy", "seo", "blogging", "whitepapers", "thought leadership", "editorial"],
    "digital_marketing": ["digital marketing", "paid ads", "sem", "email marketing", "hubspot", "marketo"],
    "analytics_attribution": ["attribution model", "ga4", "google analytics", "cac", "roi", "attribution"],
    "brand_positioning": ["brand positioning", "value proposition", "messaging framework", "icp", "positioning"],
    "campaign_execution": ["campaign_execution", "email campaign", "a/b testing", "social media marketing"],
    "budget_management": ["roi tracking", "marketing budget", "spend optimization", "vendor management"],
    "threat_detection": ["threat detection", "siem", "splunk", "sentinel", "threat hunting", "ioc", "intrusion"],
    "incident_response": ["incident response", "forensics", "playbooks", "containment", "breach", "triage"],
    "vulnerability_management": ["vulnerability", "nessus", "qualys", "cve", "patching", "triage", "scanning"],
    "security_tools": ["edr", "ids/ips", "waf", "pam", "dlp", "firewall", "antivirus"],
    "compliance_frameworks": ["iso 27001", "soc 2", "nist", "gdpr", "pci-ds", "hipaa", "compliance"],
    "cloud_security": ["cloud security", "iam", "zero-trust", "guardduty", "sentinel", "kms", "cloudtrail"],
    "scripting_automation": ["automation", "python", "powershell", "bash", "soar", "orchestration"],
    "sourcing_recruiting": ["boolean search", "linkedin recruiter", "headhunting", "sourcing", "pipeline", "time-to-fill"],
    "candidate_experience": ["candidate experience", "candidate feedback", "feedback loops", "nps", "interviews"],
    "employer_branding": ["employer brand", "glassdoor", "evp", "careers page", "recruitment marketing"],
    "hris_tools": ["workday", "greenhouse", "lever", "bamboohr", "ats", "hris"],
    "data_reporting": ["recruiting metrics", "headcount planning", "funnel analysis", "retention", "attrition"],
    "dei_inclusion": ["dei", "diversity", "inclusion", "slate", "bias reduction"],
}

def extract_jd_keywords(jd: str) -> List[str]:
    """Helper to extract relevant matching keywords from the Job Description."""
    jd_lower = jd.lower()
    found = []
    # Add tech terms
    tech_terms = {
        'sql', 'ml', 'ai', 'aws', 'gcp', 'k8s', 'dbt', 'nlp', 'api', 'ci', 'cd', 'git', 'db', 'qa', 'js', 'go', 'r', 'rust',
        'python', 'java', 'docker', 'kubernetes', 'snowflake', 'spark', 'pytorch', 'tensorflow', 'react', 'typescript'
    }
    # Standard words >= 5 characters, excluding stopwords
    words = re.findall(r'\b[a-z]{3,}\b', jd_lower)
    stopwords = {
        'experience', 'management', 'required', 'skills', 'responsibilities', 'working', 'ability',
        'with', 'from', 'this', 'that', 'they', 'have', 'been', 'will', 'your', 'about', 'their',
        'for', 'and', 'the', 'are', 'our', 'new', 'who', 'how', 'any', 'not', 'out', 'all', 'one',
        'use', 'can', 'has', 'its', 'into', 'than', 'more', 'some', 'other', 'them', 'must', 'role',
        'team', 'work', 'year', 'years'
    }
    for w in words:
        if (w in tech_terms or (len(w) >= 5 and w not in stopwords)) and w not in found:
            found.append(w)
    return found[:25]


def _deterministic_fit(profile: Dict[str, Any], jd: str, template: Dict[str, Any]) -> Dict[str, Any]:
    resume_text_lower = " ".join([
        profile.get("current_role", ""),
        " ".join(profile.get("skills", [])),
        " ".join([exp.get("role", "") + " " + exp.get("company", "") + " " + exp.get("description", "") for exp in profile.get("experience", [])]),
        " ".join([p.get("title", "") + " " + p.get("description", "") + " " + " ".join(p.get("technologies", [])) for p in profile.get("projects", [])])
    ]).lower()

    target_keywords = extract_jd_keywords(jd)
    if not target_keywords:
        target_keywords = ["python", "sql", "git", "api", "docker"]

    matched_keywords = [kw for kw in target_keywords if kw in resume_text_lower]
    missing_keywords = [kw for kw in target_keywords if kw not in resume_text_lower]

    skill_score = (len(matched_keywords) / len(target_keywords)) * 100 if target_keywords else 100

    min_exp = template.get("min_exp", 0)
    years_experience = profile.get("years_experience", 0)
    if min_exp <= 0:
        exp_score = 100
    elif years_experience >= min_exp:
        exp_score = 100
    else:
        exp_score = (years_experience / min_exp) * 100

    domain_keywords = ["retail", "saas", "fintech", "healthcare", "banking", "insurance", "consulting", "security", "data", "web", "cloud", "telecom", "automotive", "gaming"]
    jd_domain_keywords = [kw for kw in domain_keywords if kw in jd.lower()]
    if not jd_domain_keywords:
        domain_score = 100
    else:
        matched_domain = [kw for kw in jd_domain_keywords if kw in resume_text_lower]
        domain_score = (len(matched_domain) / len(jd_domain_keywords)) * 100 if jd_domain_keywords else 100

    seniority_keywords = ["senior", "lead", "architect", "manager", "director", "head", "principal"]
    jd_seniority_reqs = [kw for kw in seniority_keywords if kw in jd.lower()]
    if not jd_seniority_reqs:
        seniority_score = 100
    else:
        matched_seniority = [kw for kw in jd_seniority_reqs if kw in resume_text_lower]
        seniority_score = 100 if matched_seniority else 50

    edu_terms = ["phd", "doctorate", "master", "msc", "mba", "bachelor", "bsc", "degree"]
    jd_edu_reqs = [kw for kw in edu_terms if kw in jd.lower()]
    if not jd_edu_reqs:
        edu_score = 100
    else:
        matched_edu = [kw for kw in jd_edu_reqs if kw in resume_text_lower]
        edu_score = 100 if matched_edu else 70

    factor_scores = {
        "skill_match": skill_score,
        "experience_match": exp_score,
        "domain_relevance": domain_score,
        "education_match": edu_score,
        "seniority_match": seniority_score
    }

    weights = {
        "skill_match": 0.35,
        "experience_match": 0.25,
        "domain_relevance": 0.15,
        "seniority_match": 0.15,
        "education_match": 0.10
    }

    fit_score = round(sum(factor_scores[k] * weights[k] for k in factor_scores))

    # Apply semantic matching for dimension skills
    from services.semantic_matcher import match_skills_semantically
    skills_match = match_skills_semantically(profile.get("skills", []), DIMENSION_KEYWORDS, resume_text_lower)
    
    # Filter for template dimensions only
    final_skills_match = {}
    for d in template.get("dimensions", []):
        d_key = d["key"]
        final_skills_match[d_key] = skills_match.get(d_key, 0)

    score_rationale = (
        f"Weighted deterministic score is {fit_score}/100. Match parameters: "
        f"Core Skill Semantic Alignment: {round(skill_score)}% | "
        f"Experience Level: {years_experience} yrs vs {min_exp} required ({round(exp_score)}%) | "
        f"Domain alignment: {round(domain_score)}% | "
        f"Seniority alignment: {round(seniority_score)}% | "
        f"Education Match: {round(edu_score)}%."
    )

    missing_skills = [kw.upper() for kw in missing_keywords[:8]]
    strength_areas = [kw.upper() for kw in matched_keywords[:8]]
    hiring_confidence = "High" if fit_score >= 80 else "Medium" if fit_score >= 50 else "Low"

    if fit_score >= 85:
        recommendation = "Strong Hire"
    elif fit_score >= 70:
        recommendation = "Hire"
    elif fit_score >= 50:
        recommendation = "Maybe"
    else:
        recommendation = "Reject"

    return {
        "fit_score": fit_score,
        "shortlist_recommendation": recommendation,
        "hiring_confidence": hiring_confidence,
        "factor_breakdown": {k: round(v) for k, v in factor_scores.items()},
        "skills_match": final_skills_match,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "missing_must_haves": missing_skills,
        "key_strengths": strength_areas,
        "gaps": missing_skills,
        "score_rationale": score_rationale,
        "years_experience": years_experience
    }

def score_candidate_fit(profile: Dict[str, Any], jd: str, template: Dict[str, Any], resume_text: Optional[str] = None) -> Dict[str, Any]:
    """Computes fit score 100% deterministically based on Structured Candidate Profile vs JD.
    
    This function implements Stage 2 (Evidence Grounding) and Stage 3 (Semantic Vector Matching)
    and Stage 4 (Deterministic Engine) of the new architecture. 
    It no longer uses LLMs for subjective scoring.
    """
    import json
    from services.verification import filter_hallucinated_skills

    resume_text_safe = resume_text or ""
    
    # STAGE 2: Evidence Grounding (Anti-Hallucination)
    # Filter out skills that the AI extracted but do not actually exist in the resume.
    original_skills = profile.get("skills", [])
    if original_skills and resume_text_safe:
        verified_skills = filter_hallucinated_skills(original_skills, resume_text_safe.lower())
        profile["skills"] = verified_skills
        logger.info(f"Evidence Grounding: Dropped {len(original_skills) - len(verified_skills)} hallucinated skills.")

    # STAGE 3 & 4: Semantic Matching & Deterministic Scoring Engine
    deterministic_result = _deterministic_fit(profile, jd, template)
    
    # We return the purely deterministic result. We do not call the AI provider for a subjective score.
    # We still structure it to be compatible with the UI expectations.
    parsed = deterministic_result.copy()
    parsed["ai_evaluated"] = False # No longer subjectively evaluated by AI
    
    auth_data = parsed.setdefault("auth_data", {})
    auth_data.setdefault("rule_based_authenticity", 100)
    auth_data.setdefault("verification_score", 100)
    auth_data.setdefault("verification_risk_level", "Low Risk")
    auth_data.setdefault("verification_reasons", [])
    auth_data.setdefault("rule_flags", [])
    auth_data.setdefault("evidence_found", [])
    auth_data.setdefault("evidence_missing", [])

    risk_data = parsed.setdefault("risk_data", {})
    risk_data.setdefault("hiring_risk_score", 0)
    risk_data.setdefault("hiring_risk_level", "Low Risk")
    risk_data.setdefault("hiring_risk_factors", [])
    risk_data.setdefault("hiring_risk_reasoning", "Score is deterministically calculated.")

    parsed.setdefault("deep_probes", [])
    parsed.setdefault("technical_analysis", [])
    parsed.setdefault("behavioral_analysis", [])
    parsed.setdefault("outreach_email_draft", "")
    parsed.setdefault("overall_reasoning", "Score is 100% deterministically calculated based on grounded evidence.")
    
    return parsed
