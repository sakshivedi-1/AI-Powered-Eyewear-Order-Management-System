# Architecture Note: AI-Powered Eyewear Order Management System

## 1. System Architecture Overview
The system is built as a highly responsive, single-page application (SPA) designed to handle the complex, multi-stage lifecycle of eyewear fulfillment. 

- **Backend:** Python with FastAPI. Chosen for its extreme performance, native asynchronous capabilities, and excellent developer experience. It serves both the API endpoints and the static frontend assets.
- **Database:** SQLite3. Chosen to make the system highly portable and easy to deploy without external database dependencies or complex networking. It perfectly handles the relational data requirements of users, inventory, orders, and status logs.
- **Frontend:** Pure HTML5, Vanilla CSS, and Vanilla JavaScript. We utilized a modern "Glassmorphism" UI design to ensure a premium feel without the overhead of heavy frontend frameworks like React, ensuring lightning-fast load times.
- **Background Processes:** APScheduler handles asynchronous cron jobs (specifically the TAT prediction engine) entirely independent of the main HTTP request/response cycle.

## 2. AI Model Selection: Deterministic Stage-Weighted Scoring Algorithm
When determining how to implement the "AI" for TAT (Turn-Around Time) Prediction and Breach Alerts, we actively decided *against* using a generative Large Language Model (LLM) or a black-box Machine Learning model. 

### What We Used Instead:
We built a **Stage-Weighted Scoring Engine** that runs every 30 minutes in the background. It evaluates every active order and assigns a **Breach Probability Score (0% to 100%)**.

### Why We Chose This Approach:
Eyewear fulfillment SLA delays are not random; they are highly deterministic based on business logic. 
1. **Explainability & Trust:** Unlike neural networks where predictions are opaque, our algorithm is fully transparent. If an order is flagged with an 85% breach risk, the manager knows exactly why (e.g., *“It has consumed 80% of its SLA time and is still stuck in the high-risk 'Lab Processing' stage.”*).
2. **Speed & Cost:** The algorithm runs locally against the SQLite database in milliseconds. It costs $0 to run, requires no external API keys (like OpenAI), and never suffers from rate limits or downtime.
3. **Failure Loop Recognition:** The algorithm is specifically designed to understand the unique eyewear fulfillment lifecycle. If an order is flagged as "QC Failed - Reorder", the algorithm instantly multiplies the risk score because it knows the lab must start over, whereas a generic AI model would struggle to weight this specific domain knowledge correctly.

## 3. Integration & Notification Strategy
Once the AI determines a high-risk order (Breach Probability >= 70%), it writes an alert directly to the database and utilizes Python's built-in `smtplib` to instantly push an HTML-formatted emergency email to the store manager. This ensures proactive intervention before the customer experience is impacted.
