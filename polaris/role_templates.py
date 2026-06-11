"""
role_templates.py — Role-specific scoring dimensions, weights, and rubrics.
Each template defines:
  - label: Human readable role name
  - category: UI category grouping
  - icon: UI emoji icon
  - min_exp: minimum years experience threshold
  - must_haves: list of required skills
  - preferred: list of preferred skills
  - verification_areas: areas of claim verification
  - interview_focus: topics for recruiter focus
  - risk_indicators: risk factors checked
  - red_flags: list of domain red flags
  - hiring_signals: list of domain hiring signals
  - dimensions: ordered list of {key, label, weight (0-1, must sum to 1)}
  - rubric: scoring guidance details
"""

TEMPLATES = {
    "backend_engineer": {
        "label": 'Backend Engineer',
        "category": 'Engineering',
        "icon": '💻',
        "min_exp": 3,
        "must_haves": ['SQL', 'Databases', 'APIs', 'Python', 'Java', 'Go', 'Node.js'],
        "preferred": ['System Design', 'Caching', 'Redis', 'Kafka', 'Microservices', 'Docker'],
        "verification_areas": ['Database Design', 'Concurrency', 'API scalability'],
        "interview_focus": ['API Design patterns', 'Query Optimization', 'Distributed Caching'],
        "risk_indicators": ['Lack of testing', 'Memory leaks', 'SQL injection risks'],
        "red_flags": ['Lacks database optimization knowledge', 'No concurrency control experience', 'Weak testing habits'],
        "hiring_signals": ['Scaled databases to high throughput', 'Contributed to open source libs', 'Strong systems design fundamentals'],
        "dimensions": [{'key': 'system_design', 'label': 'System Design', 'weight': 0.22}, {'key': 'backend_development', 'label': 'Backend Dev', 'weight': 0.22}, {'key': 'coding_fundamentals', 'label': 'Coding Fundamentals', 'weight': 0.16}, {'key': 'caching_messaging', 'label': 'Caching & Messaging', 'weight': 0.14}, {'key': 'testing_quality', 'label': 'Testing & Quality', 'weight': 0.1}, {'key': 'devops_cicd', 'label': 'DevOps / CI-CD', 'weight': 0.08}, {'key': 'security', 'label': 'Security', 'weight': 0.05}, {'key': 'problem_solving', 'label': 'Problem Solving', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — Backend Engineer:\nFocus heavily on database modeling, query scaling, caching layer familiarity, and robust API development frameworks.',
    },

    "frontend_engineer": {
        "label": 'Frontend Engineer',
        "category": 'Engineering',
        "icon": '🎨',
        "min_exp": 2,
        "must_haves": ['React', 'TypeScript', 'JavaScript', 'HTML', 'CSS'],
        "preferred": ['Next.js', 'Zustand', 'Redux', 'Tailwind CSS', 'Cypress', 'Vite'],
        "verification_areas": ['Reconciliation', 'Web Performance', 'State Management'],
        "interview_focus": ['Component lifecycle', 'Core Web Vitals optimization', 'Accessibility standard WCAG'],
        "risk_indicators": ['Inline style abuse', 'No responsive layouts', 'Poor bundle size management'],
        "red_flags": ['Poor responsive design focus', 'Lacks state management depth', 'Ignoring bundle sizes'],
        "hiring_signals": ['Optimized core web vitals', 'Created custom design system components', 'Highly fluid UI/UX interactions'],
        "dimensions": [{'key': 'frontend_development', 'label': 'Frontend Dev', 'weight': 0.22}, {'key': 'typescript', 'label': 'TypeScript', 'weight': 0.18}, {'key': 'css_design_systems', 'label': 'CSS & Design Systems', 'weight': 0.14}, {'key': 'performance', 'label': 'Performance', 'weight': 0.14}, {'key': 'testing_quality', 'label': 'Testing & Quality', 'weight': 0.12}, {'key': 'accessibility', 'label': 'Accessibility', 'weight': 0.1}, {'key': 'build_tooling', 'label': 'Build Tooling', 'weight': 0.06}, {'key': 'collaboration', 'label': 'Collaboration', 'weight': 0.04}],
        "rubric": 'SCORING RUBRIC — Frontend Engineer:\nVerify knowledge of state boundaries, hydration steps, asset pipelines, accessibility (WCAG), and responsive UX metrics.',
    },

    "fullstack_engineer": {
        "label": 'Full Stack Engineer',
        "category": 'Engineering',
        "icon": '🥞',
        "min_exp": 3,
        "must_haves": ['React', 'APIs', 'SQL', 'TypeScript', 'JavaScript'],
        "preferred": ['Next.js', 'Node.js', 'Docker', 'AWS', 'Tailwind CSS'],
        "verification_areas": ['End-to-end flow', 'State sync', 'Data modeling'],
        "interview_focus": ['Full stack integration', 'TypeScript boundaries', 'Responsive layouts'],
        "risk_indicators": ['Lopsided skill profile', 'No automated tests', 'Weak SQL foundations'],
        "red_flags": ['Lopsided frontend/backend skills', 'No automated end-to-end testing', 'Weak DB serialization knowledge'],
        "hiring_signals": ['Built complex web products end-to-end', 'Proficient in unified TS frameworks', 'Implemented secure OAuth/session layers'],
        "dimensions": [{'key': 'backend_development', 'label': 'Backend Dev', 'weight': 0.2}, {'key': 'frontend_development', 'label': 'Frontend Dev', 'weight': 0.2}, {'key': 'coding_fundamentals', 'label': 'Coding Fundamentals', 'weight': 0.15}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.12}, {'key': 'typescript', 'label': 'TypeScript', 'weight': 0.1}, {'key': 'devops_cicd', 'label': 'DevOps / CI-CD', 'weight': 0.1}, {'key': 'testing_quality', 'label': 'Testing & Quality', 'weight': 0.08}, {'key': 'database_design', 'label': 'Database Design', 'weight': 0.05}],
        "rubric": 'SCORING RUBRIC — Full Stack Engineer:\nEnsure balanced capability on both client and server sides. Verify state sync, DB modeling, and build pipeline configs.',
    },

    "devops_engineer": {
        "label": 'DevOps Engineer',
        "category": 'Engineering',
        "icon": '🚀',
        "min_exp": 3,
        "must_haves": ['Docker', 'CI/CD', 'AWS', 'Kubernetes', 'Terraform'],
        "preferred": ['GitLab CI', 'GitHub Actions', 'Ansible', 'Helm', 'Prometheus'],
        "verification_areas": ['Infrastructure as Code', 'Container orchestration', 'Observability'],
        "interview_focus": ['Deployment pipelines', 'Kubernetes networking', 'Monitoring metrics'],
        "risk_indicators": ['Manual state modification', 'Lacking secrets management', 'Weak Linux scripting'],
        "red_flags": ['Manual cluster setup without IaC', 'Lacking secrets management discipline', 'Weak shell scripting'],
        "hiring_signals": ['Automated high-frequency deployment pipelines', 'Managed multi-region Kubernetes', 'Implemented comprehensive Prometheus alerting'],
        "dimensions": [{'key': 'kubernetes_containers', 'label': 'Kubernetes & Containers', 'weight': 0.22}, {'key': 'cicd_automation', 'label': 'CI/CD & Automation', 'weight': 0.18}, {'key': 'cloud_infrastructure', 'label': 'Cloud Infrastructure', 'weight': 0.18}, {'key': 'infrastructure_as_code', 'label': 'IaC', 'weight': 0.14}, {'key': 'monitoring_observability', 'label': 'Monitoring & Obs.', 'weight': 0.12}, {'key': 'security', 'label': 'Security', 'weight': 0.08}, {'key': 'scripting', 'label': 'Scripting', 'weight': 0.05}, {'key': 'collaboration', 'label': 'Collaboration', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — DevOps Engineer:\nVerify automation culture. Check state file synchronization, Helm deployments, secret generation, and metric reporting.',
    },

    "platform_engineer": {
        "label": 'Platform Engineer',
        "category": 'Engineering',
        "icon": '🏗️',
        "min_exp": 3,
        "must_haves": ['Kubernetes', 'Terraform', 'Docker', 'AWS', 'Go'],
        "preferred": ['ArgoCD', 'Backstage', 'Helm', 'gRPC', 'Service Mesh'],
        "verification_areas": ['Internal developer portals', 'Platform scaling', 'API gateway routing'],
        "interview_focus": ['Platform abstraction', 'Kubernetes operators', 'Developer workflow friction reduction'],
        "risk_indicators": ['Bespoke automation dependencies', 'No metrics standardization', 'Weak infrastructure concepts'],
        "red_flags": ['No internal developer tooling experience', 'Manual configuration drifts', 'Weak API design'],
        "hiring_signals": ['Built internal developer portals (e.g. Backstage)', 'Designed custom Kubernetes operators', 'Reduced lead time for commit deployments'],
        "dimensions": [{'key': 'internal_developer_platforms', 'label': 'Dev Platforms', 'weight': 0.22}, {'key': 'kubernetes_containers', 'label': 'Kubernetes & Containers', 'weight': 0.2}, {'key': 'infrastructure_as_code', 'label': 'IaC', 'weight': 0.16}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.14}, {'key': 'cloud_infrastructure', 'label': 'Cloud Infrastructure', 'weight': 0.12}, {'key': 'cicd_automation', 'label': 'CI/CD & Automation', 'weight': 0.08}, {'key': 'monitoring_observability', 'label': 'Monitoring & Obs.', 'weight': 0.05}, {'key': 'scripting', 'label': 'Scripting', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — Platform Engineer:\nEvaluate experience building platform abstractions for product teams. Check API standards, configuration dry-runs, and portal architectures.',
    },

    "ai_engineer": {
        "label": 'AI Engineer',
        "category": 'Data & AI',
        "icon": '🤖',
        "min_exp": 2,
        "must_haves": ['Python', 'GenAI', 'LLMs', 'RAG', 'Vector Databases'],
        "preferred": ['LangChain', 'LlamaIndex', 'Pinecone', 'Chroma', 'OpenAI APIs'],
        "verification_areas": ['RAG pipeline tuning', 'Prompt chaining', 'Context window management'],
        "interview_focus": ['Chunking strategies', 'Embeddings validation', 'Agentic loops and tool calling'],
        "risk_indicators": ['No evaluation harness', 'High token spending models', 'Ignoring prompt injection risks'],
        "red_flags": ['Generic prompt wrapper projects only', 'Ignoring API token latency & cost', 'No model evaluation framework'],
        "hiring_signals": ['Implemented advanced hybrid RAG systems', 'Deployed low-latency LLM agent flows', 'Fine-tuned models for production tasks'],
        "dimensions": [{'key': 'genai_llm', 'label': 'GenAI & LLMs', 'weight': 0.25}, {'key': 'rag_systems', 'label': 'RAG Systems', 'weight': 0.2}, {'key': 'prompt_engineering', 'label': 'Prompt Engineering', 'weight': 0.15}, {'key': 'agentic_workflows', 'label': 'Agentic Workflows', 'weight': 0.14}, {'key': 'coding_fundamentals', 'label': 'Coding Fundamentals', 'weight': 0.12}, {'key': 'testing_quality', 'label': 'Testing & Quality', 'weight': 0.08}, {'key': 'cloud_platforms', 'label': 'Cloud Platforms', 'weight': 0.06}],
        "rubric": 'SCORING RUBRIC — AI Engineer:\nFocus on practical utilization of LLMs. Check evaluation paradigms (e.g. Ragas), prompt management, token cost optimization, and embedding drift.',
    },

    "ml_engineer": {
        "label": 'ML Engineer',
        "category": 'Data & AI',
        "icon": '⚙️',
        "min_exp": 2,
        "must_haves": ['Python', 'PyTorch', 'TensorFlow', 'MLflow', 'Docker'],
        "preferred": ['SageMaker', 'Vertex AI', 'Transformers', 'CUDA', 'Triton'],
        "verification_areas": ['Model serving', 'Feature engineering', 'Validation strategies'],
        "interview_focus": ['Model quantization', 'Inference latency optimization', 'Feature store integration'],
        "risk_indicators": ['Data leakage in training', 'No evaluation metrics', 'Ignoring drift detection'],
        "red_flags": ['Jupyter notebooks only (no production code)', 'No MLOps or pipeline tracking', 'Lacks linear algebra background'],
        "hiring_signals": ['Deployed distributed model training scripts', 'Optimized inference using TensorRT/ONNX', 'Implemented real-time feature stores'],
        "dimensions": [{'key': 'model_development', 'label': 'Model Development', 'weight': 0.22}, {'key': 'mlops_deployment', 'label': 'MLOps & Deployment', 'weight': 0.2}, {'key': 'deep_learning', 'label': 'Deep Learning', 'weight': 0.16}, {'key': 'feature_engineering', 'label': 'Feature Engineering', 'weight': 0.12}, {'key': 'cloud_ml_platforms', 'label': 'Cloud ML Platforms', 'weight': 0.12}, {'key': 'software_engineering', 'label': 'Software Engineering', 'weight': 0.1}, {'key': 'experimentation', 'label': 'Experimentation', 'weight': 0.05}, {'key': 'collaboration', 'label': 'Collaboration', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — ML Engineer:\nFocus on ML pipeline structures, serialization patterns, MLOps tooling (W&B/MLflow), model quantization, and distributed training configurations.',
    },

    "data_engineer": {
        "label": 'Data Engineer',
        "category": 'Data & AI',
        "icon": '🔧',
        "min_exp": 2,
        "must_haves": ['SQL', 'Python', 'Spark', 'dbt', 'Airflow'],
        "preferred": ['Snowflake', 'BigQuery', 'Kafka', 'Databricks', 'Kubernetes'],
        "verification_areas": ['ETL pipeline scaling', 'Dimensional modeling', 'Query tuning'],
        "interview_focus": ['DAG optimizations', 'Schema evolution', 'Data quality checks'],
        "risk_indicators": ['Unpartitioned queries', 'No pipeline unit tests', 'Ignoring data contracts'],
        "red_flags": ['Unoptimized SQL query scripts', 'No data quality checks in pipelines', 'No scheduling orchestration experience'],
        "hiring_signals": ['Designed multi-terabyte data lake architectures', 'Proficient in dbt and Spark optimizations', 'Implemented automated schema drift protection'],
        "dimensions": [{'key': 'pipeline_development', 'label': 'Pipeline Dev', 'weight': 0.22}, {'key': 'data_warehousing', 'label': 'Data Warehousing', 'weight': 0.18}, {'key': 'cloud_data_platforms', 'label': 'Cloud Data Platforms', 'weight': 0.16}, {'key': 'sql_query_optimization', 'label': 'SQL & Optimization', 'weight': 0.14}, {'key': 'streaming_realtime', 'label': 'Streaming / Real-time', 'weight': 0.12}, {'key': 'data_quality', 'label': 'Data Quality', 'weight': 0.08}, {'key': 'orchestration', 'label': 'Orchestration', 'weight': 0.06}, {'key': 'collaboration', 'label': 'Collaboration', 'weight': 0.04}],
        "rubric": 'SCORING RUBRIC — Data Engineer:\nAssess data quality structures, incremental loading configurations, schema validations, query locks, and warehouse partitioning patterns.',
    },

    "data_scientist": {
        "label": 'Data Scientist',
        "category": 'Data & AI',
        "icon": '🔬',
        "min_exp": 3,
        "must_haves": ['Python', 'SQL', 'Scikit-Learn', 'A/B Testing', 'Pandas'],
        "preferred": ['Jupyter', 'R', 'XGBoost', 'Statsmodels', 'Tableau'],
        "verification_areas": ['Statistical significance', 'Feature selection', 'Model evaluations'],
        "interview_focus": ['A/B test parameters', 'Anomaly detection', 'Exploratory analysis'],
        "risk_indicators": ['Low statistical rigor', 'No validation baseline', 'Confusing correlation with causation'],
        "red_flags": ['No business metric translation', 'Outdated statistical models only', 'Lacks python production coding hygiene'],
        "hiring_signals": ['Designed robust A/B testing frameworks', 'Shipped predictive models that increased conversion', 'Strong statistics/causal inference skills'],
        "dimensions": [{'key': 'statistical_analysis', 'label': 'Statistical Analysis', 'weight': 0.22}, {'key': 'model_development', 'label': 'Model Development', 'weight': 0.2}, {'key': 'coding_fundamentals', 'label': 'Coding Fundamentals', 'weight': 0.16}, {'key': 'sql_query_optimization', 'label': 'SQL & Optimization', 'weight': 0.14}, {'key': 'data_visualization', 'label': 'Data Visualization', 'weight': 0.12}, {'key': 'business_acumen', 'label': 'Business Acumen', 'weight': 0.1}, {'key': 'experimentation', 'label': 'Experimentation', 'weight': 0.06}, {'key': 'collaboration', 'label': 'Collaboration', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — Data Scientist:\nFocus on hypothesis validation methods, statistical testing design, model selection logic, and business parameter mapping.',
    },

    "data_analyst": {
        "label": 'Data Analyst',
        "category": 'Data & AI',
        "icon": '📊',
        "min_exp": 2,
        "must_haves": ['SQL', 'Excel', 'Tableau', 'Power BI', 'Data Wrangling'],
        "preferred": ['Python', 'Pandas', 'Looker', 'SQL Optimization'],
        "verification_areas": ['KPI calculation', 'Cohort analysis', 'Data cleanup'],
        "interview_focus": ['SQL Joins and Windowing', 'Dashboard performance', 'Familiarity with tracking metrics'],
        "risk_indicators": ['Vague metric interpretations', 'Weak join logic comprehension', 'Poor storytelling'],
        "red_flags": ['Basic reporting dashboards without insights', 'Lacks SQL joins/window functions', 'Weak chart selection aesthetics'],
        "hiring_signals": ['Uncovered data anomalies leading to cost savings', 'Created highly adopted executive BI dashboards', 'Strong predictive modeling using SQL/Python'],
        "dimensions": [{'key': 'sql_query_optimization', 'label': 'SQL & Optimization', 'weight': 0.25}, {'key': 'data_visualization', 'label': 'Data Visualization', 'weight': 0.2}, {'key': 'reporting', 'label': 'Reporting', 'weight': 0.18}, {'key': 'data_quality', 'label': 'Data Quality', 'weight': 0.15}, {'key': 'business_acumen', 'label': 'Business Acumen', 'weight': 0.12}, {'key': 'tools_proficiency', 'label': 'Tools Proficiency', 'weight': 0.08}, {'key': 'communication', 'label': 'Communication', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — Data Analyst:\nEvaluate capability in writing clean, readable analytical queries. Verify KPI definitions, dashboard layouts, and communication clarity.',
    },

    "bi_analyst": {
        "label": 'BI Analyst',
        "category": 'Data & AI',
        "icon": '💡',
        "min_exp": 2,
        "must_haves": ['Tableau', 'Power BI', 'SQL', 'Data Modeling', 'ETL'],
        "preferred": ['Snowflake', 'dbt', 'SSAS', 'Looker'],
        "verification_areas": ['Star schema modeling', 'Dashboard caching', 'Calculated fields'],
        "interview_focus": ['Data warehouse structures', 'Performance tuning dashboards', 'Stakeholder requirements translation'],
        "risk_indicators": ['No data model comprehension', 'Slow dashboard reports', 'Weak SQL optimization knowledge'],
        "red_flags": ['Stale reporting structures', 'No self-service BI user enablement', 'Weak data modeling alignment'],
        "hiring_signals": ['Designed enterprise data warehouse star schemas', 'Automated complex metric derivations', 'Migrated legacy BI tools to modern platforms'],
        "dimensions": [{'key': 'data_visualization', 'label': 'Data Visualization', 'weight': 0.25}, {'key': 'reporting', 'label': 'Reporting', 'weight': 0.2}, {'key': 'data_warehousing', 'label': 'Data Warehousing', 'weight': 0.18}, {'key': 'sql_query_optimization', 'label': 'SQL & Optimization', 'weight': 0.15}, {'key': 'business_acumen', 'label': 'Business Acumen', 'weight': 0.12}, {'key': 'tools_proficiency', 'label': 'Tools Proficiency', 'weight': 0.08}, {'key': 'attention_to_detail', 'label': 'Attention to Detail', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — BI Analyst:\nFocus on data modeling (star/snowflake), calculated measures, data latency optimization, and alignment on business metrics.',
    },

    "product_manager": {
        "label": 'Product Manager',
        "category": 'Product',
        "icon": '🎯',
        "min_exp": 3,
        "must_haves": ['Roadmaps', 'User Stories', 'Product Strategy', 'KPIs', 'Agile'],
        "preferred": ['Mixpanel', 'SQL', 'A/B Testing', 'Jira', 'Figma'],
        "verification_areas": ['Feature delivery impact', 'User discovery loops', 'OKR alignment'],
        "interview_focus": ['Product discovery methods', 'Prioritization frameworks', 'Data-driven decisions'],
        "risk_indicators": ['No metrics provided', 'Weak technical comprehension', 'No shipped product evidence'],
        "red_flags": ['Feature factory focus without outcomes', 'Weak technical comprehension', 'No data-backed decision metrics'],
        "hiring_signals": ['Launched major products with high organic growth', 'Conducted extensive user discovery validation', 'Strong stakeholder prioritization metrics'],
        "dimensions": [{'key': 'product_strategy', 'label': 'Product Strategy', 'weight': 0.22}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.18}, {'key': 'data_analytics', 'label': 'Data & Analytics', 'weight': 0.15}, {'key': 'technical_fluency', 'label': 'Technical Fluency', 'weight': 0.12}, {'key': 'user_research', 'label': 'User Research', 'weight': 0.12}, {'key': 'agile_delivery', 'label': 'Agile Delivery', 'weight': 0.1}, {'key': 'communication', 'label': 'Communication', 'weight': 0.06}, {'key': 'leadership', 'label': 'Leadership', 'weight': 0.05}],
        "rubric": 'SCORING RUBRIC — Product Manager:\nAssess roadmap alignment, feature metrics, prioritized delivery models, and executive communication formatting.',
    },

    "technical_product_manager": {
        "label": 'Technical Product Manager',
        "category": 'Product',
        "icon": '🛠️',
        "min_exp": 3,
        "must_haves": ['Technical Specs', 'APIs', 'System Architecture', 'Agile', 'Roadmaps'],
        "preferred": ['SQL', 'Distributed Systems', 'Cloud Platforms', 'Jira'],
        "verification_areas": ['Technical spec design', 'API requirements mapping', 'Cross-team dependencies'],
        "interview_focus": ['Engineering tradeoffs', 'System scaling impact', 'Technical prioritization patterns'],
        "risk_indicators": ['Weak technical specs', 'Low systems comprehension', 'Vague PM outcome claims'],
        "red_flags": ['No system architecture understanding', 'Acts as project manager only', 'Weak technical specification writing'],
        "hiring_signals": ['Defined complex API product strategies', 'Worked closely with platform engineering on scale', 'Led migration of legacy monolithic architectures'],
        "dimensions": [{'key': 'technical_fluency', 'label': 'Technical Fluency', 'weight': 0.25}, {'key': 'product_strategy', 'label': 'Product Strategy', 'weight': 0.18}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.15}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'agile_delivery', 'label': 'Agile Delivery', 'weight': 0.12}, {'key': 'data_analytics', 'label': 'Data & Analytics', 'weight': 0.1}, {'key': 'communication', 'label': 'Communication', 'weight': 0.05}, {'key': 'leadership', 'label': 'Leadership', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — Technical PM:\nEvaluate systems level PM experience. Verify API specs, database scaling familiarity, and developer tooling lifecycle.',
    },

    "business_analyst": {
        "label": 'Business Analyst',
        "category": 'Product',
        "icon": '📈',
        "min_exp": 2,
        "must_haves": ['Requirements Gathering', 'User Stories', 'Process Flows', 'SQL', 'Excel'],
        "preferred": ['Jira', 'Tableau', 'BPMN', 'Visio'],
        "verification_areas": ['Process mapping accuracy', 'Stakeholder interviews', 'Data analysis modeling'],
        "interview_focus": ['Requirement validation loops', 'UAT creation', 'SQL aggregations'],
        "risk_indicators": ['Vague process definitions', 'No data capabilities', 'Weak documentation examples'],
        "red_flags": ['Unclear requirements documentation', 'No process maps or diagrams', 'Weak ROI forecasting capability'],
        "hiring_signals": ['Optimized supply chain/finance operations', 'Drafted detailed user stories and test cases', 'Facilitated major corporate system rollouts'],
        "dimensions": [{'key': 'requirements_sourcing', 'label': 'Requirements Sourcing', 'weight': 0.22}, {'key': 'data_analytics', 'label': 'Data & Analytics', 'weight': 0.2}, {'key': 'reporting', 'label': 'Reporting', 'weight': 0.18}, {'key': 'process_optimization', 'label': 'Process Optimization', 'weight': 0.14}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'agile_delivery', 'label': 'Agile Delivery', 'weight': 0.1}, {'key': 'attention_to_detail', 'label': 'Attention to Detail', 'weight': 0.04}, {'key': 'communication', 'label': 'Communication', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — Business Analyst:\nCheck process cataloging methods, logic charts, data analysis capabilities, and verification techniques.',
    },

    "strategy_consultant": {
        "label": 'Strategy Consultant',
        "category": 'Consulting',
        "icon": '💼',
        "min_exp": 4,
        "must_haves": ['Business Strategy', 'Financial Modeling', 'Market Research', 'Excel', 'PPT'],
        "preferred": ['MBA', 'Management Consulting', 'DCF Analysis', 'Tableau'],
        "verification_areas": ['Strategic recommendations impact', 'Financial models accuracy', 'C-suite presentations'],
        "interview_focus": ['Market sizing frameworks', 'Valuation methodology', 'Corporate strategy analysis'],
        "risk_indicators": ['Lack of data outcomes', 'Vague consultancy project descriptions', 'No modeling credentials'],
        "red_flags": ['Academic slide decks without execution', 'No actual business case metrics', 'Weak financial modeling skills'],
        "hiring_signals": ['Advised senior executives on market entry', 'Constructed custom valuation/DCF spreadsheets', 'Led cross-functional restructuring projects'],
        "dimensions": [{'key': 'business_acumen', 'label': 'Business Acumen', 'weight': 0.25}, {'key': 'financial_modeling', 'label': 'Financial Modeling', 'weight': 0.2}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.18}, {'key': 'reporting', 'label': 'Reporting', 'weight': 0.15}, {'key': 'data_analytics', 'label': 'Data & Analytics', 'weight': 0.12}, {'key': 'problem_solving', 'label': 'Problem Solving', 'weight': 0.06}, {'key': 'communication', 'label': 'Communication', 'weight': 0.04}],
        "rubric": 'SCORING RUBRIC — Strategy Consultant:\nVerify business context mapping, quantitative modeling (DCF/scenario analysis), market studies, and presentation outlines.',
    },

    "customer_success_manager": {
        "label": 'Customer Success Manager',
        "category": 'Sales & GTM',
        "icon": '🗣️',
        "min_exp": 2,
        "must_haves": ['Account Management', 'NRR', 'Retention', 'Onboarding', 'NPS'],
        "preferred": ['Gainsight', 'Salesforce', 'Churn reduction', 'Customer Health'],
        "verification_areas": ['NRR growth metrics', 'Retention rate calculations', 'Onboarding health metrics'],
        "interview_focus": ['Renewal strategies', 'Upsell identification', 'Escalation workflows'],
        "risk_indicators": ['Low retention outcomes', 'No client portfolio numbers', 'Vague customer relations metrics'],
        "red_flags": ['High client churn rates in past roles', 'No renewal/upsell ownership', 'Passive relationship management'],
        "hiring_signals": ['Increased net revenue retention (NRR) to >110%', 'Created proactive onboarding frameworks', 'Resolved enterprise crisis churn threats'],
        "dimensions": [{'key': 'account_management', 'label': 'Account Management', 'weight': 0.22}, {'key': 'onboarding_adoption', 'label': 'Onboarding & Adoption', 'weight': 0.18}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.18}, {'key': 'problem_solving', 'label': 'Problem Solving', 'weight': 0.14}, {'key': 'up_selling', 'label': 'Up-selling & Expansion', 'weight': 0.12}, {'key': 'customer_metrics', 'label': 'Customer Metrics', 'weight': 0.1}, {'key': 'communication', 'label': 'Communication', 'weight': 0.06}],
        "rubric": 'SCORING RUBRIC — CSM:\nFocus on metrics including retention rates, health scoring methodologies, escalations, renewal metrics, and expansion sales.',
    },

    "solutions_engineer": {
        "label": 'Solutions Engineer',
        "category": 'Sales & GTM',
        "icon": '🤝',
        "min_exp": 2,
        "must_haves": ['Product Demos', 'APIs', 'Technical Sales', 'Pre-Sales', 'Presentation'],
        "preferred": ['SQL', 'Cloud Platforms', 'Coding Skills', 'Salesforce'],
        "verification_areas": ['Technical demo efficacy', 'Objection handling metrics', 'Custom POC creations'],
        "interview_focus": ['POC scoping methods', 'API integration design', 'Executive technical presentations'],
        "risk_indicators": ['Weak technical skills', 'Lack of closing alignment', 'No specific ARR closed metrics'],
        "red_flags": ['Generic demo presentations only', 'No coding/API configuration skills', 'Weak pre-sales technical scope'],
        "hiring_signals": ['Built custom integrations to close $1M+ ARR deals', 'Mapped enterprise architectures to SaaS APIs', 'Reduced technical sales cycle time by 30%'],
        "dimensions": [{'key': 'product_knowledge', 'label': 'Product Knowledge', 'weight': 0.25}, {'key': 'technical_fluency', 'label': 'Technical Fluency', 'weight': 0.2}, {'key': 'communication', 'label': 'Communication', 'weight': 0.18}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.15}, {'key': 'coding_fundamentals', 'label': 'Coding Fundamentals', 'weight': 0.1}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.08}, {'key': 'problem_solving', 'label': 'Problem Solving', 'weight': 0.04}],
        "rubric": 'SCORING RUBRIC — Solutions Engineer:\nVerify pre-sales experience, customization limits (POCs), API configuration, developer alignment, and client coordination.',
    },

    "engineering_manager": {
        "label": 'Engineering Manager',
        "category": 'Leadership',
        "icon": '👥',
        "min_exp": 6,
        "must_haves": ['People Management', 'Software Engineering', 'System Design', 'Agile', 'Hiring'],
        "preferred": ['Budgeting', 'Scrum Master', 'Mentorship', 'Jira'],
        "verification_areas": ['Hiring and growth loops', 'Team delivery outputs', 'Architecture guidance'],
        "interview_focus": ['Conflict resolution', 'Career growth planning', 'Technical execution structures'],
        "risk_indicators": ['No execution outcomes', 'High team churn rates', 'Weak system design comprehension'],
        "red_flags": ['Micromanagement behavior', 'No active mentorship/talent growth', 'Lacks technical credibility'],
        "hiring_signals": ['Managed and scaled teams to 15+ engineers', 'Implemented high-performing agile sprint loops', 'High retention rates of direct reports'],
        "dimensions": [{'key': 'team_management', 'label': 'Team Management', 'weight': 0.25}, {'key': 'software_engineering', 'label': 'Software Engineering', 'weight': 0.18}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.15}, {'key': 'agile_delivery', 'label': 'Agile Delivery', 'weight': 0.12}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'culture_fit', 'label': 'Culture Fit', 'weight': 0.1}, {'key': 'budget_management', 'label': 'Budget Management', 'weight': 0.05}, {'key': 'communication', 'label': 'Communication', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — Engineering Manager:\nAssess leadership profiles, talent onboarding, execution metrics (sprints), distributed system designs, and team stability.',
    },

    "director_engineering": {
        "label": 'Director of Engineering',
        "category": 'Leadership',
        "icon": '👑',
        "min_exp": 8,
        "must_haves": ['Team Management', 'Delivery at Scale', 'Budget Management', 'Product Strategy', 'KPIs'],
        "preferred": ['Multi-team coordination', 'Vendor Contracts', 'Executive alignment'],
        "verification_areas": ['Portfolio execution', 'Budget planning accuracy', 'Hiring program metrics'],
        "interview_focus": ['Multi-team alignment', 'Resource allocation strategies', 'Engineering metrics (DORA)'],
        "risk_indicators": ['Lack of strategic execution metrics', 'Low scale experience', 'Weak product strategy alignment'],
        "red_flags": ['Disconnected from architectural decisions', 'Lacks budget forecasting control', 'No organizational metrics alignment'],
        "hiring_signals": ['Managed multiple engineering departments', 'Designed engineering career growth ladders', 'Successfully delivered multi-year product lines'],
        "dimensions": [{'key': 'delivery_scale', 'label': 'Delivery & Scale', 'weight': 0.22}, {'key': 'team_management', 'label': 'Team Management', 'weight': 0.2}, {'key': 'budget_management', 'label': 'Budget Management', 'weight': 0.16}, {'key': 'product_strategy', 'label': 'Product Strategy', 'weight': 0.14}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'culture_fit', 'label': 'Culture Fit', 'weight': 0.1}, {'key': 'system_design', 'label': 'System Design', 'weight': 0.04}, {'key': 'communication', 'label': 'Communication', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — Director of Engineering:\nFocus on delivery scaling metrics, budget coordination, organizational design, multi-team management, and vendor SLAs.',
    },

    "head_of_ai": {
        "label": 'Head of AI',
        "category": 'Leadership',
        "icon": '🧠',
        "min_exp": 6,
        "must_haves": ['GenAI', 'Model Development', 'Product Strategy', 'Team Management', 'Deep Learning'],
        "preferred": ['Budgeting', 'LLM Serving', 'Research Publications', 'MLOps'],
        "verification_areas": ['AI roadmap execution', 'Compute budget optimization', 'Model deployment accuracy'],
        "interview_focus": ['AI compliance frameworks', 'Compute allocation strategies', 'Sourcing AI talent'],
        "risk_indicators": ['Low shipping outcomes', 'Weak MLOps understanding', 'Ignoring cost/latency bounds'],
        "red_flags": ['AI hype focus without business value', 'No experience shipping LLMs to production', 'Lacks deep ML theory background'],
        "hiring_signals": ['Established and scaled corporate AI labs', 'Designed custom model pre-training strategies', 'Integrated AI agents into core revenue channels'],
        "dimensions": [{'key': 'genai_llm', 'label': 'GenAI & LLMs', 'weight': 0.22}, {'key': 'model_development', 'label': 'Model Development', 'weight': 0.18}, {'key': 'product_strategy', 'label': 'Product Strategy', 'weight': 0.16}, {'key': 'team_management', 'label': 'Team Management', 'weight': 0.14}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'budget_management', 'label': 'Budget Management', 'weight': 0.1}, {'key': 'deep_learning', 'label': 'Deep Learning', 'weight': 0.05}, {'key': 'communication', 'label': 'Communication', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — Head of AI:\nEvaluate experience shipping commercial ML/AI services. Verify compute budget setups, organizational scaling, RAG strategies, and regulatory plans.',
    },

    "vp_engineering": {
        "label": 'VP of Engineering',
        "category": 'Leadership',
        "icon": '🌟',
        "min_exp": 10,
        "must_haves": ['Delivery at Scale', 'Team Management', 'Budget Management', 'Product Strategy', 'KPIs'],
        "preferred": ['Org Design', 'Board Presentation', 'Investor relations', 'Enterprise Architecture'],
        "verification_areas": ['Organizational scaling loops', 'Corporate budget allocations', 'Board alignment metrics'],
        "interview_focus": ['Executive leadership structures', 'Enterprise roadmapping', 'Succession planning models'],
        "risk_indicators": ['No organizational metric targets', 'Weak strategy alignment metrics', 'Short executive tenures'],
        "red_flags": ['Weak executive presence', 'No experience with board presentations', 'Disconnected from recruitment strategies'],
        "hiring_signals": ['Led organizations of 100+ engineers', 'Managed multi-million dollar budgets', 'Partnered with CEO on technical mergers/acquisitions'],
        "dimensions": [{'key': 'delivery_scale', 'label': 'Delivery & Scale', 'weight': 0.25}, {'key': 'team_management', 'label': 'Team Management', 'weight': 0.2}, {'key': 'budget_management', 'label': 'Budget Management', 'weight': 0.18}, {'key': 'product_strategy', 'label': 'Product Strategy', 'weight': 0.15}, {'key': 'stakeholder_management', 'label': 'Stakeholder Mgmt', 'weight': 0.12}, {'key': 'culture_fit', 'label': 'Culture Fit', 'weight': 0.07}, {'key': 'communication', 'label': 'Communication', 'weight': 0.03}],
        "rubric": 'SCORING RUBRIC — VP of Engineering:\nEvaluate high level engineering leadership. Verify organizational design charts, budget forecasting systems, cross-business metrics, and recruitment loops.',
    },

    "security_engineer": {
        "label": 'Security Engineer',
        "category": 'Engineering',
        "icon": '🛡️',
        "min_exp": 3,
        "must_haves": ['Penetration Testing', 'Cryptography', 'IAM', 'Application Security', 'Network Security'],
        "preferred": ['OWASP Top 10', 'SAST/DAST', 'Kubernetes Security', 'OAuth', 'CISSP'],
        "verification_areas": ['Vulnerability remediation', 'Secure coding design', 'Access control policy'],
        "interview_focus": ['Threat modeling', 'Secure system architectures', 'Incident response coordination'],
        "risk_indicators": ['Weak secure coding habits', 'Unfamiliar with OWASP top 10', 'Manual security audits only'],
        "red_flags": ['Ignoring core access controls', 'Unfamiliar with basic SSL/TLS handshakes', 'No experience with automated vulnerability tools'],
        "hiring_signals": ['Designed zero-trust IAM frameworks', 'Conducted advanced network penetration tests', 'Found critical zero-days'],
        "dimensions": [
            {'key': 'security', 'label': 'Security', 'weight': 0.3},
            {'key': 'cloud_infrastructure', 'label': 'Cloud Infra', 'weight': 0.15},
            {'key': 'kubernetes_containers', 'label': 'K8s & Containers', 'weight': 0.12},
            {'key': 'software_engineering', 'label': 'Software Eng', 'weight': 0.12},
            {'key': 'system_design', 'label': 'System Design', 'weight': 0.12},
            {'key': 'monitoring_observability', 'label': 'Monitoring & Obs', 'weight': 0.08},
            {'key': 'testing_quality', 'label': 'Testing & Quality', 'weight': 0.06},
            {'key': 'communication', 'label': 'Communication', 'weight': 0.05}
        ],
        "rubric": 'SCORING RUBRIC — Security Engineer:\nVerify cryptography fundamentals, IAM configurations, API security gateways, threat modeling paradigms, and SAST/DAST pipeline setups.',
    },

    "general": {
        "label": 'General / Custom Role',
        "category": 'General',
        "icon": '📋',
        "min_exp": 0,
        "must_haves": [],
        "preferred": [],
        "verification_areas": ['Core skill application', 'Timeline relevance'],
        "interview_focus": ['Functional expertise', 'Deliverables outcomes'],
        "risk_indicators": ['Weak experience details', 'Gaps in timeline'],
        "red_flags": ['Weak experience details', 'Gaps in timeline', 'Unquantified accomplishments'],
        "hiring_signals": ['Clear career growth track', 'Quantified business results', 'Excellent verbal/written articulation'],
        "dimensions": [{'key': 'core_technical_skills', 'label': 'Core Technical Skills', 'weight': 0.25}, {'key': 'relevant_experience', 'label': 'Relevant Experience', 'weight': 0.22}, {'key': 'domain_knowledge', 'label': 'Domain Knowledge', 'weight': 0.18}, {'key': 'communication', 'label': 'Communication', 'weight': 0.12}, {'key': 'problem_solving', 'label': 'Problem Solving', 'weight': 0.1}, {'key': 'culture_fit', 'label': 'Culture Fit', 'weight': 0.07}, {'key': 'leadership', 'label': 'Leadership', 'weight': 0.04}, {'key': 'growth_potential', 'label': 'Growth Potential', 'weight': 0.02}],
        "rubric": 'SCORING RUBRIC — General Role:\nEvaluate base candidate parameters, timeline continuity, outcome details, and general domain relevance match rates.',
    },

}

# Flat list for API/frontend consumption
TEMPLATE_LIST = [
    {
        "id": k,
        "label": v["label"],
        "category": v["category"],
        "icon": v["icon"],
        "min_exp": v.get("min_exp", 0),
        "must_haves": v.get("must_haves", []),
        "preferred": v.get("preferred", []),
        "verification_areas": v.get("verification_areas", []),
        "interview_focus": v.get("interview_focus", []),
        "risk_indicators": v.get("risk_indicators", []),
        "red_flags": v.get("red_flags", []),
        "hiring_signals": v.get("hiring_signals", []),
        "rubric": v.get("rubric", ""),
    }
    for k, v in TEMPLATES.items()
]

def get_template(template_id: str) -> dict:
    return TEMPLATES.get(template_id, TEMPLATES["general"])

def build_skills_schema(template: dict) -> dict:
    return {d["key"]: 0 for d in template["dimensions"]}

def build_skills_prompt_section(template: dict) -> str:
    lines = [f'    "{d["key"]}": 0' for d in template["dimensions"]]
    return "  \"skills_match\": {\n" + ",\n".join(lines) + "\n  }"
