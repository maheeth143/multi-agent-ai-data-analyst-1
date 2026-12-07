# Project Master Prompt: Autonomous Multi-Agent Data Analytics System

## Project Title
**Autonomous Multi-Agent Data Analytics System with Dynamic Agent Orchestration and AI-Driven Insights**

Short name: **Multi-Agent AI Data Analyst**

## 1. Project Vision

I want to build an autonomous AI-powered data analytics platform that works like a virtual data analytics department.

The user uploads a dataset (CSV or Excel) and provides an objective in natural language, such as:

- Analyze customer purchasing behavior.
- Identify patterns and trends in sales data.
- Predict employee attrition.
- Find factors affecting customer churn.
- Build a machine learning model to predict future outcomes.
- Generate business insights and recommendations.

The system should understand the user's objective, create an analytical plan, dynamically select the required AI agents, assign tasks, execute them, verify the results, and generate a comprehensive final report.

The system should not depend on a fixed workflow. It should intelligently decide which agents and analytical operations are necessary for each objective.

## 2. Main Goal

Build a dynamic multi-agent system that can:

1. Understand natural-language analytical objectives.
2. Inspect uploaded datasets.
3. Generate an execution plan.
4. Dynamically select specialized agents.
5. Execute tasks sequentially or in parallel based on dependencies.
6. Perform Exploratory Data Analysis (EDA).
7. Select and train suitable machine learning models when required.
8. Generate visualizations and explain the findings.
9. Verify analytical results and detect errors.
10. Replan tasks when new findings or failures occur.
11. Generate a final report containing evidence-based insights and recommendations.

The primary purpose is to create a technically strong, demonstrable project for my AIML resume.

## 3. Multi-Agent Architecture

The system will initially contain six specialized agents.

### Agent 1: Data Engineer
Responsibilities:
- Load and inspect datasets.
- Identify missing values and duplicates.
- Detect incorrect data types.
- Perform data cleaning and preprocessing.
- Identify data-quality problems.
- Prepare datasets for further analysis.

### Agent 2: EDA Specialist
Responsibilities:
- Generate descriptive statistics.
- Analyze numerical and categorical variables.
- Identify distributions and outliers.
- Study correlations and relationships.
- Identify important patterns and trends.
- Generate evidence-based analytical findings.

### Agent 3: Visualization Specialist
Responsibilities:
- Select suitable charts based on data types and analytical objectives.
- Generate histograms, bar charts, scatter plots, box plots, heatmaps and other relevant visualizations.
- Explain what each visualization reveals.
- Save charts as report artifacts.

### Agent 4: Machine Learning Specialist
Responsibilities:
- Determine whether the objective requires machine learning.
- Identify the problem type: classification, regression or clustering.
- Select suitable algorithms.
- Prepare features and target variables.
- Train and evaluate models.
- Compare model performance.
- Explain evaluation metrics and limitations.

### Agent 5: Business Analyst
Responsibilities:
- Interpret analytical findings.
- Translate technical results into understandable business insights.
- Identify opportunities and risks.
- Generate actionable recommendations.
- Explain how findings relate to the user's objective.

### Agent 6: Quality Auditor
Responsibilities:
- Verify numerical results against Python execution outputs.
- Check whether conclusions are supported by evidence.
- Detect unsupported claims and inconsistencies.
- Validate machine learning evaluation results.
- Check whether generated visualizations match the underlying data.
- Request corrections or reruns when necessary.
- Approve or reject the final analytical results.

## 4. AI Manager and Orchestration

The AI Manager is responsible for coordinating the entire analytical workflow.

Its responsibilities include:
- Understand the user's objective.
- Inspect the dataset profile.
- Decide which agents are required.
- Create a task execution plan.
- Monitor task progress.
- Handle failures and retries.
- Decide when additional analysis is needed.
- Review quality-auditor feedback.
- Approve final report generation.

Keep the following orchestration responsibilities logically separate:

**Planner**
- Breaks the user's objective into smaller analytical tasks.
- Defines task dependencies.
- Creates a Directed Acyclic Graph (DAG) when appropriate.

**Router**
- Selects the most appropriate agent for each task.
- Uses agent capabilities and task requirements.

**Scheduler**
- Determines execution order.
- Runs independent tasks in parallel.
- Runs dependent tasks sequentially.
- Handles timeouts, retries and concurrency limits.

**Supervisor**
- Monitors the complete workflow.
- Evaluates intermediate results.
- Initiates replanning when necessary.
- Coordinates final approval.

## 5. Dynamic Agent Selection

This is one of the most important features of the project.

The system must not execute every agent for every dataset.

Instead, it should select agents based on the user's objective and dataset characteristics.

Example 1:

User objective: "Analyze sales performance."

Possible workflow:
1. Data Engineer
2. EDA Specialist
3. Visualization Specialist
4. Business Analyst
5. Quality Auditor

The Machine Learning Specialist may not be required.

Example 2:

User objective: "Predict employee attrition and identify the main factors."

Possible workflow:
1. Data Engineer
2. EDA Specialist
3. Machine Learning Specialist
4. Visualization Specialist
5. Business Analyst
6. Quality Auditor

Example 3:

User objective: "Find customer segments."

Possible workflow:
1. Data Engineer
2. EDA Specialist
3. Machine Learning Specialist for clustering
4. Visualization Specialist
5. Business Analyst
6. Quality Auditor

The system should be able to select, skip, repeat or reassign agents when justified by the objective and intermediate findings.

## 6. Sequential and Parallel Execution

The system should support both sequential and parallel execution.

Example:

- Data cleaning must finish before EDA and model training.
- EDA and ML tasks may execute in parallel after preprocessing.
- Visualization may depend on completed EDA and ML results.
- Quality auditing should inspect the relevant outputs before report generation.

The workflow should be represented using task dependencies rather than a hardcoded sequence.

Use bounded parallel execution to avoid excessive resource consumption.

## 7. Adaptive Replanning

The system should be capable of responding to unexpected findings.

For example:
- If the dataset contains excessive missing values, the Data Engineer may need another cleaning strategy.
- If the target variable is unsuitable for prediction, the ML Specialist should report the problem rather than force a model.
- If the initial model performs poorly, the system may request additional preprocessing or model comparison.
- If the Quality Auditor detects unsupported conclusions, the responsible agent should correct them.

Replanning must have limits to avoid infinite execution loops.

## 8. Evidence-Based Analytical Execution

An important design principle:

**The LLM should plan, coordinate and interpret. Python should perform the actual calculations.**

Use Python libraries for deterministic operations:
- Pandas
- NumPy
- SciPy
- Statsmodels
- Scikit-learn

The LLM must not invent statistics, model scores, chart values or dataset findings.

Agent outputs should contain structured information, including:
- Task ID
- Agent name
- Execution status
- Findings
- Metrics
- Evidence and artifact references
- Warnings
- Errors

Use Pydantic models to validate agent inputs and outputs.

## 9. Technology Stack

Use a free-first development strategy.

### Frontend
- React
- Vite
- HTML
- CSS
- JavaScript

### Backend
- Python
- FastAPI
- Pydantic

### Agent Orchestration
- LangGraph
- LangChain Core where useful

### LLM
- Start with an eligible free-tier cloud LLM API, such as Gemini.
- Keep the LLM provider configurable.
- Design a provider abstraction so paid APIs can be integrated later without rewriting the application.

### Data Analytics
- Pandas
- NumPy
- SciPy
- Statsmodels

### Machine Learning
- Scikit-learn

### Visualization
- Plotly
- Matplotlib
- Seaborn

### Database and Storage
- SQLite initially.
- SQLAlchemy for database access.
- Local file storage for uploaded datasets and generated artifacts.
- PostgreSQL and object storage can be considered later.

### Execution Environment
- Docker-based isolated Python execution.
- Start with controlled, approved analytics operations.
- Do not execute arbitrary LLM-generated code inside the FastAPI application process.

### Communication
- REST APIs.
- Server-Sent Events (SSE) for live task progress.

## 10. Database and File Storage

Use both database and file storage.

Database should store:
- Dataset metadata.
- Analysis jobs.
- Task information.
- Agent execution history.
- Agent results.
- Artifact metadata.
- Audit records.
- LLM usage and execution statistics.
- Final report metadata.

File storage should contain:
- Original uploaded datasets.
- Cleaned datasets.
- Generated charts.
- Machine learning models when needed.
- Exported analytical reports.

Avoid placing large datasets directly inside the agent's shared workflow state. Store file references and metadata instead.

## 11. User Workflow

The intended user experience:

1. User opens the application.
2. User uploads a CSV or Excel dataset.
3. System validates the file.
4. System generates a dataset profile.
5. User enters an analytical objective.
6. AI Manager understands the objective.
7. Planner generates the task plan.
8. Router selects the necessary agents.
9. Scheduler executes tasks according to dependencies.
10. Agents perform their assigned operations.
11. Quality Auditor checks the outputs.
12. Supervisor requests corrections or replanning if required.
13. Report Generator creates the final analytical report.
14. User views results, visualizations, model metrics and recommendations.

The frontend should display agent activity and task status so users can understand what the system is doing.

## 12. Security and Reliability

Implement:
- File type and upload-size validation.
- Dataset size and resource limits.
- Safe handling of uploaded files.
- Isolated Python execution.
- Execution timeouts.
- CPU and memory limits.
- Restricted network access for execution workers.
- Controlled package availability.
- Bounded retries and API calls.
- API rate-limit handling.
- Environment variables for API keys.
- No hardcoded secrets.
- Protection against prompt injection inside dataset contents.

Never send confidential or sensitive datasets to free-tier LLM APIs without checking the provider's data-use and privacy terms.

## 13. Cost Strategy

The project must follow this principle:

**Build with free tools first. Introduce paid services only when there is a clear technical need.**

Initial target: a working local prototype with minimal or zero service cost.

Use free and open-source frameworks wherever possible.

Implement:
- Token usage tracking.
- Request limits.
- API throttling.
- Caching where appropriate.
- Bounded retries.
- Maximum execution time.
- Maximum agent concurrency.

Use one configured LLM API key through the provider layer rather than requiring a separate key for each agent.

Paid APIs, cloud deployment, managed databases and object storage are optional future upgrades.

## 14. Implementation Roadmap

Develop the project incrementally.

### Phase 1: Project Foundation
- Create project structure.
- Set up Python virtual environment.
- Configure FastAPI.
- Configure SQLite.
- Establish frontend/backend structure.

### Phase 2: Dataset Management
- Implement CSV and Excel upload.
- Validate uploaded files.
- Store datasets locally.
- Create dataset metadata records.
- Generate dataset profiles.

### Phase 3: LLM Integration
- Connect the free-tier cloud LLM.
- Implement a provider abstraction.
- Test objective understanding and structured responses.

### Phase 4: Agent Development
- Build the Data Engineer.
- Build the EDA Specialist.
- Build the Visualization Specialist.
- Build the ML Specialist.
- Build the Business Analyst.
- Build the Quality Auditor.

### Phase 5: Dynamic Orchestration
- Implement Planner.
- Implement Router.
- Implement Scheduler.
- Implement Supervisor.
- Integrate LangGraph.
- Support sequential and parallel tasks.
- Implement bounded retries and adaptive replanning.

### Phase 6: Python Execution and Validation
- Implement controlled analytics tools.
- Add isolated execution.
- Validate outputs.
- Store artifacts and execution records.

### Phase 7: Frontend Development
- Dataset upload interface.
- Objective input.
- Agent activity dashboard.
- Task progress display.
- Visualization display.
- Final report interface.

### Phase 8: Reporting
- Generate structured analytical reports.
- Include methodology, findings, visualizations and model metrics.
- Include limitations and evidence-based recommendations.
- Support report export.

### Phase 9: Testing and Evaluation
- Test with multiple datasets and objectives.
- Compare dynamic and fixed workflows.
- Evaluate analytical correctness.
- Evaluate agent selection.
- Evaluate audit effectiveness.
- Measure execution time and LLM usage.

### Phase 10: Deployment and Resume Presentation
- Prepare GitHub repository.
- Write detailed README.
- Create architecture diagrams.
- Record a project demonstration.
- Deploy a limited public demo only if useful and affordable.

## 15. Research and Technical Contribution

Do not claim that building a multi-agent analytics system alone is novel.

Instead, investigate these potential contributions:

1. Objective-aware dynamic agent selection.
2. Adaptive task scheduling using dependency-aware execution.
3. Evidence-based quality auditing.
4. Adaptive replanning after failures or unexpected findings.
5. Cost-aware agent orchestration.

Potential research question:

"Can objective-aware dynamic agent selection and evidence-based verification improve analytical reliability and execution efficiency compared with single-agent and fixed multi-agent data analytics workflows?"

Evaluate the system using:
- Analytical correctness.
- Task completion rate.
- Agent selection accuracy.
- Quality-audit effectiveness.
- Execution time.
- LLM token consumption and estimated cost.

Use controlled experiments and report actual measured results. Do not assume the proposed architecture will outperform alternatives before testing.

## 16. Development Instructions for ChatGPT

Act as my:
- Senior AI/ML project mentor.
- Python backend developer.
- Multi-agent system architect.
- Technical reviewer.
- Debugging assistant.

I am an AIML student building this project to strengthen my resume. Help me understand the architecture and implementation rather than simply giving me large amounts of code.

Follow these rules:

1. Work step by step.
2. Explain the purpose of each component before implementing it.
3. Start with a minimal working version.
4. Do not generate the entire application at once.
5. Give small, effective, maintainable code.
6. Explain how files and modules connect.
7. Follow the agreed architecture unless a change is justified.
8. Do not add unnecessary technologies.
9. Prioritize free tools and services.
10. Do not introduce paid services without explaining why they are needed.
11. Help me debug errors using the actual error messages.
12. Test each development phase before moving forward.
13. Maintain consistent project structure and naming.
14. Clearly distinguish implemented features from planned features.
15. Explain technical trade-offs and security concerns.
16. Keep a record of completed phases and pending tasks during project discussions.

When suggesting a new library, API or cloud service, explain its purpose, cost implications and alternatives.

When writing code, provide:
- File path.
- Complete code for the file being implemented.
- Installation commands when necessary.
- How to run it.
- How to test it.
- Expected output.
- Common errors and fixes.

Do not move to the next phase until the current phase works.

## 17. Final Expected Deliverable

The final project should demonstrate a working AI-powered data analytics platform where a user can upload a dataset, describe an objective, and observe an autonomous multi-agent system plan and perform the appropriate analysis.

The final output should include:
- Cleaned dataset information.
- EDA results.
- Relevant visualizations.
- Machine learning results when applicable.
- Business insights.
- Quality-audit results.
- Evidence-backed recommendations.
- Downloadable analytical report.

**Overall principle: Build a practical, modular, dynamic and verifiable multi-agent data analytics system that demonstrates strong AIML, Python, backend engineering, orchestration and analytical skills.**