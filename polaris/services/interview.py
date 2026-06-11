import logging
from typing import Dict, Any, List
from providers.service import AIService
from authenticity import compute_verification_details

logger = logging.getLogger("polaris.services.interview")

SKILL_VERIFICATION_TEMPLATES = {
    "python": {
        "claim": "Proficiency in Python programming",
        "verification_question": "Explain the difference between multiprocessing and multithreading in Python, and when you would use one over the other.",
        "strong_answer_indicators": "Mentions the Global Interpreter Lock (GIL), CPU-bound vs I/O-bound tasks, and concrete libraries like multiprocessing or threading.",
        "weak_answer_indicators": "Suggests threads bypass the GIL for CPU-bound tasks, or fails to define what the GIL is.",
        "red_flags": "Claims Python threads run on multiple CPU cores in parallel for pure Python compute tasks.",
        "follow_up_questions": "How does asyncio differ from multithreading?"
    },
    "sql": {
        "claim": "Relational database querying and optimization",
        "verification_question": "How would you identify and optimize a slow-running SQL query?",
        "strong_answer_indicators": "Mentions EXPLAIN plans, indexing strategies, identifying bottlenecks like tablescans, and restructuring joins.",
        "weak_answer_indicators": "Vague suggestions like 'rewrite the query' or 'add index to all columns' without analysis.",
        "red_flags": "Does not know what an EXPLAIN plan is or suggests indexes always speed up write operations.",
        "follow_up_questions": "What is the difference between a clustered and non-clustered index?"
    },
    "docker": {
        "claim": "Containerization using Docker",
        "verification_question": "Explain how multi-stage builds work in Docker and why they are beneficial.",
        "strong_answer_indicators": "Describes separating the build environment from the runtime environment to reduce final image size and security attack surface.",
        "weak_answer_indicators": "Fails to explain that intermediate stages are discarded, only mentions basic layering.",
        "red_flags": "Does not understand how multi-stage builds reduce image size or suggests it requires running multiple containers.",
        "follow_up_questions": "How do you minimize Docker build caching issues?"
    },
    "kubernetes": {
        "claim": "Kubernetes container orchestration",
        "verification_question": "What is the difference between a Readiness probe and a Liveness probe in a Kubernetes Pod?",
        "strong_answer_indicators": "Correctly defines Liveness as determining when to restart a container, and Readiness as determining when to route traffic to the container.",
        "weak_answer_indicators": "Confuses the two, or explains them in vague terms of 'checking if it is running'.",
        "red_flags": "Recommends using a liveness probe to handle database connectivity failures, causing cascading restarts.",
        "follow_up_questions": "How would you debug a pod stuck in CrashLoopBackOff?"
    },
    "react": {
        "claim": "Frontend development with React",
        "verification_question": "Explain the virtual DOM reconciliation process and how keys help React optimize rendering.",
        "strong_answer_indicators": "Describes diffing algorithms, O(n) rendering optimization, virtual DOM tree comparison, and how unique keys prevent unnecessary DOM node re-creations.",
        "weak_answer_indicators": "Vague answers like 'reconciliation updates the page fast' without explaining how keys work.",
        "red_flags": "Thinks React key index is always safe to use for dynamically changing lists, or does not know what virtual DOM is.",
        "follow_up_questions": "What are React Hooks rules?"
    },
    "aws": {
        "claim": "Cloud deployment using AWS",
        "verification_question": "How do you design a high-availability architecture on AWS for a 3-tier web application?",
        "strong_answer_indicators": "Mentions multi-AZ deployments, Auto Scaling Groups (ASG), Application Load Balancers (ALB), and multi-AZ RDS databases.",
        "weak_answer_indicators": "Only mentions single instance setup or lacks load balancing/multi-AZ concepts.",
        "red_flags": "Suggests storing session data locally on EC2 instances without sharing/sticky sessions in an autoscaling group.",
        "follow_up_questions": "How would you handle security groups and subnets for this architecture?"
    },
    "git": {
        "claim": "Version control using Git",
        "verification_question": "Explain the difference between git merge and git rebase, and when you would use each.",
        "strong_answer_indicators": "Explains git rebase rewriting history to keep linear commits vs git merge preserving full history with merge commits.",
        "weak_answer_indicators": "Only says 'both combine branches' without understanding history rewriting or risk on shared branches.",
        "red_flags": "Does not know how to resolve conflicts or claims rebase should be done on main/public branches.",
        "follow_up_questions": "What is git cherry-pick?"
    },
    "machine learning": {
        "claim": "Machine learning model development",
        "verification_question": "What is overfitting, and how do you prevent it in a machine learning model?",
        "strong_answer_indicators": "Mentions cross-validation, regularization (L1/L2), dropout, early stopping, pruning, or getting more training data.",
        "weak_answer_indicators": "Confuses overfitting with underfitting or gives vague solutions.",
        "red_flags": "Recommends training on the test set to resolve overfitting.",
        "follow_up_questions": "What is the difference between bias and variance?"
    },
    "typescript": {
        "claim": "TypeScript type safety",
        "verification_question": "Explain the difference between interfaces and type aliases, and when you would use one over the other.",
        "strong_answer_indicators": "Mentions declaration merging for interfaces, and union/intersection types or mapped types for type aliases.",
        "weak_answer_indicators": "Says they are identical without noting interface extension behavior.",
        "red_flags": "Does not understand what type safety or compilation is in TypeScript.",
        "follow_up_questions": "What does the 'unknown' type represent?"
    },
    "node": {
        "claim": "Node.js backend development",
        "verification_question": "Explain the event loop in Node.js and how it handles asynchronous I/O operations.",
        "strong_answer_indicators": "Mentions call stack, event queue, libuv thread pool, and non-blocking I/O.",
        "weak_answer_indicators": "Suggests Node.js is multithreaded by default for all JavaScript code execution.",
        "red_flags": "Thinks callbacks run immediately or blocks the event loop with heavy computation without understanding impacts.",
        "follow_up_questions": "How does process.nextTick() work?"
    },
    "java": {
        "claim": "Backend development with Java",
        "verification_question": "Explain how Java garbage collection works, particularly the difference between G1 and ZGC, and how you would tune JVM parameters for latency.",
        "strong_answer_indicators": "Mentions heap memory regions (Eden, Survivor, Tenured), garbage collection phases (marking, sweeping, compacting), pauses, and specific tuning flags like -Xmx or -XX:+UseG1GC.",
        "weak_answer_indicators": "Mentions that Java cleans up memory automatically but doesn't know what JVM or heap spaces are.",
        "red_flags": "Suggests calling System.gc() in production code to optimize garbage collection latency.",
        "follow_up_questions": "What is the difference between JVM Stack and Heap memory?"
    },
    "c++": {
        "claim": "Systems programming with C++",
        "verification_question": "What are smart pointers in C++11/14, and how do unique_ptr and shared_ptr manage resource lifetimes?",
        "strong_answer_indicators": "Explains RAII, unique_ptr owning a resource exclusively with move-only semantics, shared_ptr using reference counting, and weak_ptr resolving circular dependencies.",
        "weak_answer_indicators": "Confuses unique_ptr and shared_ptr, or does not know what reference counting is.",
        "red_flags": "Suggests using raw pointers and manually calling delete for memory management in modern C++ codebases without justification.",
        "follow_up_questions": "What is object copying vs moving in C++?"
    },
    "go": {
        "claim": "Concurrent programming in Go/Golang",
        "verification_question": "How do Goroutines differ from OS threads, and how do channels prevent race conditions in Go concurrent programs?",
        "strong_answer_indicators": "Mentions M:N scheduler, stack size difference (kilobytes vs megabytes), CSP model, and buffered vs unbuffered channels.",
        "weak_answer_indicators": "Explains goroutines as simple OS threads, or is unaware of channel blocking behaviors.",
        "red_flags": "Suggests using global variables without mutexes or channels to share state across multiple concurrent goroutines.",
        "follow_up_questions": "What is the select statement used for in Go?"
    },
    "rust": {
        "claim": "System safety with Rust",
        "verification_question": "Explain the concepts of Ownership, Borrowing, and Lifetimes in Rust, and how the compiler prevents data races.",
        "strong_answer_indicators": "Details the borrow checker, single owner rule, mutable vs immutable reference rules, and how lifetimes guarantee reference validity at compile time.",
        "weak_answer_indicators": "Vague descriptions of 'safety' without being able to explain lifetime annotations or ownership transfer.",
        "red_flags": "Suggests using 'unsafe' block as a standard way to bypass compiler errors without concrete safety justification.",
        "follow_up_questions": "What is the difference between String and &str in Rust?"
    },
    "angular": {
        "claim": "Frontend development with Angular",
        "verification_question": "What are Angular directives, and what is the difference between component, structural, and attribute directives?",
        "strong_answer_indicators": "Correctly identifies components as directives with templates, structural directives modifying DOM layout (*ngIf, *ngFor), and attribute directives changing appearance/behavior.",
        "weak_answer_indicators": "Confuses structural directives with components, or cannot explain how custom directives are created.",
        "red_flags": "Suggests manipulating the DOM directly using document.getElementById inside an Angular component class.",
        "follow_up_questions": "Explain how Angular's dependency injection works."
    },
    "vue": {
        "claim": "Frontend development with Vue.js",
        "verification_question": "Explain the Vue 3 Composition API compared to the Options API, and how reactivity works using ref and reactive.",
        "strong_answer_indicators": "Mentions setup function, code organization advantages, ES6 Proxies for reactivity in Vue 3 vs Object.defineProperty in Vue 2, and primitive vs object wrapping.",
        "weak_answer_indicators": "Does not know the difference between ref and reactive, or cannot explain what the Composition API is.",
        "red_flags": "Thinks Vue 3 reactive objects can be safely destructured without losing reactivity (without using toRefs).",
        "follow_up_questions": "What is computed properties caching vs methods in Vue?"
    },
    "terraform": {
        "claim": "Infrastructure as Code with Terraform",
        "verification_question": "What is the purpose of the Terraform state file, and how do you manage concurrency and lock state in a team environment?",
        "strong_answer_indicators": "Explains state files mapping real-world infrastructure to configuration, using remote backends (like S3/GCS), and state locking via DynamoDB/Consul.",
        "weak_answer_indicators": "Vague references to saving config, doesn't know what state locking is, or recommends committing state files to git.",
        "red_flags": "Suggests checking terraform.tfstate containing sensitive credentials into a public GitHub repository.",
        "follow_up_questions": "What is the difference between terraform plan and terraform apply?"
    },
    "spark": {
        "claim": "Big Data processing with Apache Spark",
        "verification_question": "Explain the difference between transformations and actions in Apache Spark, and what lazy evaluation means.",
        "strong_answer_indicators": "Defines transformations (map, filter) as lazy operations creating DAGs, and actions (collect, count) triggering actual execution, optimizing query plans.",
        "weak_answer_indicators": "Confuses map/filter with actions, or does not understand DAG or lazy execution.",
        "red_flags": "Suggests calling .collect() on a multi-terabyte dataset in a production driver node.",
        "follow_up_questions": "What is the difference between narrow and wide dependencies?"
    },
    "kafka": {
        "claim": "Event streaming with Apache Kafka",
        "verification_question": "How do partitions scale consumption in Kafka, and what is the role of a consumer group?",
        "strong_answer_indicators": "Details partition level concurrency, consumer groups offset tracking, partition rebalancing, and message ordering guarantees within a single partition.",
        "weak_answer_indicators": "Thinks multiple consumers in a group can read the same partition concurrently to speed up throughput.",
        "red_flags": "Does not understand that partition ordering is only guaranteed per partition, not globally across the entire topic.",
        "follow_up_questions": "What is log compaction in Kafka?"
    },
    "redis": {
        "claim": "Caching and data structures with Redis",
        "verification_question": "Explain the different Redis persistence options (RDB vs AOF) and when you would use one over the other.",
        "strong_answer_indicators": "Explains RDB as point-in-time snapshots, AOF as append-only log of write operations, their performance trade-offs, and hybrid modes.",
        "weak_answer_indicators": "Believes Redis is strictly in-memory and all data is lost instantly on restart, or does not know what AOF stands for.",
        "red_flags": "Recommends Redis as the primary ACID relational database for core transactional financial records.",
        "follow_up_questions": "How does Redis handle cache eviction under memory pressure?"
    },
    "graphql": {
        "claim": "API design using GraphQL",
        "verification_question": "What is the N+1 problem in GraphQL queries, and how do you resolve it using DataLoader?",
        "strong_answer_indicators": "Explains how nested queries trigger multiple database queries, and DataLoader batches and caches load requests to resolve it in a single query.",
        "weak_answer_indicators": "Does not know what N+1 query pattern is or suggests using standard caching to solve all nesting query delays.",
        "red_flags": "Claims GraphQL automatically eliminates database overhead without custom resolvers or data loaders.",
        "follow_up_questions": "What is the difference between Query and Mutation in GraphQL?"
    },
    "mongodb": {
        "claim": "NoSQL databases with MongoDB",
        "verification_question": "How does indexing in MongoDB improve query performance, and what is a compound index?",
        "strong_answer_indicators": "Explains B-Tree indexes, compound indexes covering multiple fields, index prefix rules, and analyzing queries using .explain().",
        "weak_answer_indicators": "Cannot explain how a compound index differs from a single-field index, or suggests indexing every single field.",
        "red_flags": "Asserts compound index order (e.g. {a: 1, b: 1}) works identically for query filters on field b alone without field a.",
        "follow_up_questions": "What is a replica set in MongoDB?"
    },
    "ci/cd": {
        "claim": "Continuous Integration / Continuous Deployment",
        "verification_question": "Explain the difference between Continuous Delivery and Continuous Deployment, and what a blue-green deployment strategy is.",
        "strong_answer_indicators": "Continuous Delivery requires manual approval to deploy to production, Continuous Deployment is fully automated. Blue-green uses two identical environments to ensure zero downtime.",
        "weak_answer_indicators": "Confuses delivery and deployment, or does not know what staging vs production environments do.",
        "red_flags": "Suggests building production assets directly on the live production web servers during deploy phases.",
        "follow_up_questions": "What is the purpose of a build stage in a CI pipeline?"
    }
}

DEFAULT_PROBES = [
    {
        "claim": "General engineering design patterns",
        "verification_question": "Can you explain the difference between composition and inheritance in software design, and why one is preferred over the other?",
        "strong_answer_indicators": "Mentions code reusability, coupling, flexibility, 'has-a' vs 'is-a' relationships, and maintaining clean APIs.",
        "weak_answer_indicators": "Says composition is always better without explaining why, or confuses basic OOP definitions.",
        "red_flags": "Does not understand basic inheritance or polymorphic behaviors.",
        "follow_up_questions": "Give a quick scenario where inheritance makes absolute sense."
    },
    {
        "claim": "Testing and code quality",
        "verification_question": "What is the difference between unit testing, integration testing, and end-to-end testing?",
        "strong_answer_indicators": "Explains scope of testing, mock usage, database states, speed/cost trade-offs, and regression safety.",
        "weak_answer_indicators": "Vague answers stating that unit test tests small parts, others test larger without detail on isolation.",
        "red_flags": "Thinks unit testing should talk to live external APIs.",
        "follow_up_questions": "How do you define test coverage?"
    },
    {
        "claim": "System optimization",
        "verification_question": "How do you identify performance bottlenecks in an application that is running slow?",
        "strong_answer_indicators": "Mentions profiling tools, API latencies, CPU/memory analysis, network constraints, or database query optimizations.",
        "weak_answer_indicators": "Vague tips to 'optimize the code' without measuring or profiling.",
        "red_flags": "Suggests blindly rewriting code or scaling servers without analyzing logs or metrics first.",
        "follow_up_questions": "What tool would you use for profiling?"
    }
]

def build_probes_prompt(resume_text: str, jd: str) -> str:
    return f"""You are a technical interviewer. Generate a targeted technical interview question (probe) for EVERY significant claim, role, project, and primary skill listed in the candidate's resume.
For each probe, specify:
1. The exact claim being verified.
2. The verification question.
3. Indicators of a strong answer.
4. Indicators of a weak answer (exaggeration warning signs).
5. Definite red flags (proof of lack of knowledge).
6. 1-2 follow-up questions.

RESUME TEXT:
{resume_text}

JOB DESCRIPTION:
{jd}

JSON SCHEMA:
[
  {{
    "claim": "Direct quote or claim from the resume",
    "verification_question": "Technical question verifying this claim",
    "strong_answer_indicators": "Detailed indicators of a strong answer",
    "weak_answer_indicators": "Exaggeration warning signs or vague answers",
    "red_flags": "Definite errors or proof of false claims",
    "follow_up_questions": "Follow-up question(s)"
  }}
]"""

def get_deterministic_fallback_probes(profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate template verification questions for every skill, job, and project listed in the profile."""
    logger.info("Executing deterministic fallback interview probe generation")
    probes = []
    
    # 1. Skills probes
    skills_lower = [s.lower() for s in profile.get("skills", [])]
    for key, template in SKILL_VERIFICATION_TEMPLATES.items():
        if key in skills_lower or any(key in s for s in skills_lower):
            p = template.copy()
            probes.append(p)
            
    # 2. Experience probes
    for exp in profile.get("experience", []):
        role = exp.get("role", "Developer")
        company = exp.get("company", "Company")
        probes.append({
            "claim": f"Professional experience as {role} at {company}",
            "verification_question": f"Can you detail your primary achievements and technical contributions while working as a {role} at {company}?",
            "strong_answer_indicators": "Mentions concrete technical challenges, names specific tools/methodologies, and cites quantified metrics (e.g. productivity gains or latency reductions).",
            "weak_answer_indicators": "Vague overview of day-to-day duties without detailing individual impact or business outcomes.",
            "red_flags": "Inability to explain the core business or system architecture of the role, or contradicts details listed in the resume.",
            "follow_up_questions": f"What was the most challenging technical project you delivered at {company}?"
        })
        
    # 3. Projects probes
    for proj in profile.get("projects", []):
        title = proj.get("title", "Project")
        techs = ", ".join(proj.get("technologies", []))
        tech_clause = f" using {techs}" if techs else ""
        probes.append({
            "claim": f"Delivery of project: {title}{tech_clause}",
            "verification_question": f"Walk me through the system design of project '{title}'. How did you build it, and what technical challenges did you face?",
            "strong_answer_indicators": "Explains architectural patterns, data flow, integration details, and justifies why the chosen technologies were suitable.",
            "weak_answer_indicators": "Generic descriptions of the project's purpose without technical details on implementation or code structure.",
            "red_flags": "Does not know how the technologies were integrated or basic coding principles related to the claimed stack.",
            "follow_up_questions": f"If you had to rebuild project '{title}' from scratch today, what design decisions would you change?"
        })

    # 4. Education probes
    education = profile.get("education")
    if isinstance(education, list):
        for edu in education:
            if isinstance(edu, dict):
                deg = edu.get("degree", "Degree")
                inst = edu.get("institution", "Institution")
                yr = edu.get("year", "")
                yr_clause = f" ({yr})" if yr else ""
                probes.append({
                    "claim": f"Earned {deg} from {inst}{yr_clause}",
                    "verification_question": f"Can you describe a major project, thesis, or coursework from your {deg} at {inst} that is most relevant to this role?",
                    "strong_answer_indicators": "Clearly describes the academic focus, details specific methodology or tools used, and connects the academic learning directly to practical engineering skills.",
                    "weak_answer_indicators": "Vague description of general coursework without mentioning any specific projects or concepts.",
                    "red_flags": "Cannot recall any projects, courses, or professors from the claimed degree program, or gives details that conflict with the timeline.",
                    "follow_up_questions": f"How has the theoretical foundation from your studies at {inst} influenced your practical coding practices?"
                })

    # 5. Achievement probes
    achievements = profile.get("achievements")
    if isinstance(achievements, list):
        for ach in achievements:
            if isinstance(ach, str) and ach.strip():
                probes.append({
                    "claim": f"Achievement / Metric: {ach}",
                    "verification_question": f"Regarding your achievement '{ach}', could you explain the measurement methodology and the specific steps you took to deliver this result?",
                    "strong_answer_indicators": "Explains the baseline, the exact tools/mechanisms used to optimize or deliver the result, and quantifies the post-implementation impact with confidence.",
                    "weak_answer_indicators": "Attributes the metric entirely to the 'team' without clarifying their own personal technical contributions, or cannot explain how the percentage/number was computed.",
                    "red_flags": "Admits the numbers were arbitrary placeholders or cannot explain basic terminology related to the optimization.",
                    "follow_up_questions": "What unexpected trade-offs or bottlenecks did you encounter during this optimization?"
                })

    if not probes:
        probes = DEFAULT_PROBES.copy()
        
    return probes

def generate_interview_probes(profile: Dict[str, Any], resume_text: str, jd: str) -> List[Dict[str, Any]]:
    """Generate interview probes deterministically using a comprehensive local playbook."""
    return get_deterministic_fallback_probes(profile)

def generate_interview_blueprint(profile: Dict[str, Any], resume_text: str, jd: str, template: dict) -> dict:
    """Generates a structured, deterministic Interview Blueprint containing all required validation steps."""
    logger.info("Generating structured Interview Blueprint")
    
    # 1. Career Review (Trajectory overview)
    name = profile.get("candidate_name") or "The candidate"
    current_role = profile.get("current_role") or "Candidate"
    yoe = profile.get("years_experience", 0)
    
    companies = []
    for exp in profile.get("experience", []):
        comp = exp.get("company")
        if comp and comp not in companies:
            companies.append(comp)
            
    companies_str = f" at companies including {', '.join(companies[:3])}" if companies else ""
    career_review = (
        f"{name} has a professional history representing approximately {yoe} years of experience, "
        f"culminating in their current role as '{current_role}'{companies_str}. "
        f"Their career path highlights alignment with the {template.get('label', 'target')} role profile, "
        f"and key verification checks have been mapped below to ensure a rigorous evaluation."
    )
    
    # 2. Technical Validation (Mapped verification questions for claimed must-haves)
    must_haves = template.get("must_haves", [])
    skills_lower = [s.lower() for s in profile.get("skills", [])]
    
    technical_validation = []
    for skill in must_haves:
        skill_lower = skill.lower()
        matched_template = None
        for key, temp in SKILL_VERIFICATION_TEMPLATES.items():
            if key == skill_lower or key in skill_lower:
                matched_template = temp
                break
        
        if matched_template:
            technical_validation.append({
                "area": skill,
                "question": matched_template["verification_question"],
                "expected_signal": matched_template["strong_answer_indicators"],
                "red_flag": matched_template["red_flags"]
            })
        else:
            technical_validation.append({
                "area": skill,
                "question": f"Can you describe a challenging scenario where you applied {skill} in your previous projects?",
                "expected_signal": f"Mentions architectural patterns, edge cases, and optimization details associated with {skill}.",
                "red_flag": f"Inability to explain core concepts or basic definitions of {skill}."
            })
            
    if not technical_validation:
        technical_validation.append({
            "area": "Core Domain Expertise",
            "question": "Can you explain how you keep up with best practices and optimize system performance in your core technical area?",
            "expected_signal": "Discusses profiling tools, benchmarking, and structured learning resources.",
            "red_flag": "No structured optimization approach or unfamiliar with basic benchmarking."
        })

    # 3. Project Deep Dive (Mapped system design questions)
    project_deep_dive = []
    projects = profile.get("projects", [])
    if projects:
        for p in projects[:2]:
            title = p.get("title", "Project")
            techs = ", ".join(p.get("technologies", []))
            tech_clause = f" using {techs}" if techs else ""
            project_deep_dive.append({
                "project": title,
                "question": f"Walk me through the system architecture of the '{title}' project. Why did you choose the technologies you used, and what bottlenecks did you resolve?",
                "expected_signal": "Mentions concrete scalability trade-offs, database choices, caching mechanisms, or system boundaries.",
                "red_flag": "Vague description of project functionality without technical architecture details."
            })
    else:
        exps = profile.get("experience", [])
        if exps:
            for exp in exps[:2]:
                company = exp.get("company", "previous employer")
                role = exp.get("role", "Engineer")
                project_deep_dive.append({
                    "project": f"Role at {company}",
                    "question": f"In your role as {role} at {company}, what was the most complex technical system you worked on? Walk me through its design.",
                    "expected_signal": "Discusses multi-component flows, data modeling, concurrency constraints, or deploy orchestration.",
                    "red_flag": "Cannot explain how the systems they worked on were integrated or structured."
                })
        else:
            project_deep_dive.append({
                "project": "General Engineering Delivery",
                "question": "Can you walk me through the system design of the most complex software system you have built and deployed?",
                "expected_signal": "Details microservices, APIs, database indexing, caching strategies, and data modeling choices.",
                "red_flag": "Struggles with basic data flow or systems partitioning design."
            })

    # 4. Behavioral Assessment (Process and collaboration probes)
    behavioral_assessment = []
    focus_areas = template.get("interview_focus", [])
    if focus_areas:
        for fa in focus_areas[:3]:
            behavioral_assessment.append({
                "topic": fa,
                "question": f"Regarding your experience in '{fa}', can you describe a time when you had to make a critical design tradeoff under tight deadlines?",
                "expected_signal": "Mentions clear criteria used for evaluation, communication with stakeholders, and mitigation of technical debt.",
                "red_flag": "No structured evaluation of tradeoffs or bypassing stakeholder communication entirely."
            })
    else:
        behavioral_assessment.append({
            "topic": "Collaboration & Delivery",
            "question": "Describe a scenario where you had a strong technical disagreement with a peer or stakeholder. How did you resolve it?",
            "expected_signal": "Focuses on objective data, constructive communication, and commitment to project goals.",
            "red_flag": "Passive avoidance, escalation without discussion, or purely personal conflict framing."
        })

    # 5. Verification Questions (Probes directly targeted at claims_requiring_validation)
    auth_data = compute_verification_details(profile, resume_text)
    claims = auth_data.get("claims_requiring_validation", [])
    guidance = auth_data.get("recruiter_guidance", [])
    
    verification_questions = []
    for idx, claim in enumerate(claims):
        if claim == "No critical inconsistencies found.":
            continue
        guide = guidance[idx] if idx < len(guidance) else "Verify this claim in detail."
        verification_questions.append({
            "claim": claim,
            "question": f"Regarding the point in your timeline or experience: '{claim}', can you elaborate on the exact context, dates, and your individual contributions?",
            "expected_signal": "Provides clear, consistent chronology, and specific details without hesitation or self-contradiction.",
            "red_flag": "Hesitation, inconsistent dates, or inability to explain overlapping timelines or low-metric projects.",
            "guidance": guide
        })
        
    if not verification_questions:
        verification_questions.append({
            "claim": "General timeline and achievements",
            "question": "Can you walk me through your career transitions over the last 5 years, highlighting your primary reasons for changing roles?",
            "expected_signal": "Clear professional narrative with logical career transitions.",
            "red_flag": "Inconsistent dates or evasive answers regarding transitions.",
            "guidance": "Verify timeline stability and transition motivations."
        })

    # 6. Follow-up Questions (Mapped followups from matched skills templates)
    follow_up_questions = []
    for skill in must_haves:
        skill_lower = skill.lower()
        for key, temp in SKILL_VERIFICATION_TEMPLATES.items():
            if key == skill_lower or key in skill_lower:
                follow_up_questions.append({
                    "skill": skill,
                    "question": temp["follow_up_questions"]
                })
                
    if not follow_up_questions:
        follow_up_questions.append({
            "skill": "System Scaling",
            "question": "How do you identify and monitor bottlenecks in production environments?"
        })

    return {
        "career_review": career_review,
        "technical_validation": technical_validation,
        "project_deep_dive": project_deep_dive,
        "behavioral_assessment": behavioral_assessment,
        "verification_questions": verification_questions,
        "follow_up_questions": follow_up_questions,
        "expected_strong_signals": template.get("hiring_signals", []),
        "expected_weak_signals": template.get("risk_indicators", []),
        "red_flags": template.get("red_flags", [])
    }
