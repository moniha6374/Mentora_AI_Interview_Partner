# 🤖 AI Interview Practice Partner

An AI-powered interview preparation platform that helps students and job seekers practice technical and HR interviews through an intelligent virtual interviewer. The system evaluates each response independently, provides personalized feedback, generates detailed performance analytics, and allows users to download a professional interview report.

---

# 📖 Table of Contents

- About the Project
- Problem Statement
- Solution
- Key Features
- Technology Stack
- Project Architecture
- Project Workflow
- Installation
- How to Run
- Evaluation System
- Performance Dashboard
- Report Generation
- Folder Structure
- Future Enhancements
- Author
- License

---

# 📌 About the Project

Preparing for technical interviews can be difficult because candidates often do not receive personalized feedback after practicing. Many interview preparation platforms provide only questions without evaluating communication skills, technical knowledge, or behavioral responses.

AI Interview Practice Partner solves this problem by acting as an AI interviewer. It asks interview questions based on the selected role, evaluates every answer independently using Artificial Intelligence, and generates a detailed performance report with improvement suggestions.

---

# ❗ Problem Statement

Many interview preparation platforms have the following limitations:

- No personalized feedback
- Same evaluation for every answer
- No detailed performance analysis
- No communication assessment
- No behavioral evaluation
- No downloadable professional report

Candidates do not know their strengths and weaknesses after completing a mock interview.

---

# 💡 Solution

AI Interview Practice Partner provides a complete AI-based interview experience.

The application:

- Conducts AI-powered mock interviews.
- Generates role-based interview questions.
- Evaluates each answer independently.
- Calculates technical, communication, and behavioral scores separately.
- Generates detailed AI feedback.
- Suggests improved answers.
- Creates a downloadable PDF interview report.
- Displays a professional performance dashboard.

---

# 🚀 Key Features

### Resume Upload

Upload resume before starting the interview.

---

### AI Interview

Conducts role-based interview using Google Gemini AI.

---

### Dynamic Question Generation

Generates interview questions based on:

- Selected Job Role
- Resume
- Experience Level

---

### Independent Question Evaluation

Every interview question is evaluated separately.

Each question receives:

- Individual Score
- Strengths
- Weaknesses
- Suggested Improved Answer

---

### Performance Dashboard

Displays:

- Overall Score
- Communication Score
- Technical Score
- Behavioral Score
- Question-wise Scores
- Interview Date
- Interview Time

---

### Performance Animation

Based on overall score:

🏆 Score 9–10

- Celebration Animation
- Congratulations Message

😊 Score 4–8

- Encouragement Message

💪 Score 0–3

- Motivation Animation
- Practice Recommendation

---

### PDF Report

Generate and download a professional interview report containing:

- Candidate Details
- Question-wise Analysis
- Overall Performance
- AI Feedback
- Improvement Suggestions

---

# 🛠 Technology Stack

## Frontend

- Streamlit
- HTML
- CSS

## Backend

- Python

## Artificial Intelligence

- Google Gemini API

## Database

- SQLite

## Libraries

- Pandas
- NumPy
- ReportLab
- SpeechRecognition
- PyPDF2
- gTTS
- Streamlit Components

---

# 🏗 Project Architecture

User

↓

Resume Upload

↓

Role Selection

↓

Google Gemini AI

↓

Interview Questions

↓

User Answers

↓

AI Evaluation

↓

Question-wise Scoring

↓

Performance Dashboard

↓

PDF Report Generation

↓

Download Report

---

# 🔄 Project Workflow

### Step 1

Open the application.

---

### Step 2

Upload Resume.

---

### Step 3

Select Interview Role.

Example:

- Data Analyst
- Software Engineer
- Machine Learning Engineer
- Cloud Engineer
- Python Developer

---

### Step 4

AI generates interview questions.

---

### Step 5

User answers every question.

---

### Step 6

Gemini AI evaluates each answer independently.

Evaluation Parameters:

- Technical Accuracy
- Communication
- Behavioral Skills
- Completeness
- Relevance
- Confidence

---

### Step 7

System calculates:

- Question Score
- Overall Score
- Technical Score
- Communication Score
- Behavioral Score

---

### Step 8

Performance Dashboard is displayed.

---

### Step 9

Generate downloadable PDF report.

---

# ⚙ Installation

Clone the repository

```bash
git clone https://github.com/yourusername/AI-Interview-Practice-Partner.git
```

Move into project folder

```bash
cd AI-Interview-Practice-Partner
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run the application

```bash
streamlit run app.py
```

---

# 📊 Evaluation System

Each question is evaluated independently.

## Scoring Criteria

| Score | Performance |
|--------|-------------|
| 9–10 | Excellent |
| 7–8 | Good |
| 5–6 | Average |
| 3–4 | Weak |
| 0–2 | Poor |

The Overall Score is calculated as:

```
Average of all Question Scores
```

---

# 📈 Performance Dashboard

The dashboard displays:

- Overall Score
- Communication Score
- Technical Score
- Behavioral Score
- Question-wise Scores
- Interview Date
- Interview Time
- Personalized AI Feedback
- Performance Animation

---

# 📄 PDF Report

The downloadable report includes:

- Candidate Information
- Interview Role
- Question-wise Evaluation
- Individual Scores
- Strengths
- Weaknesses
- Suggested Answers
- Overall Performance
- AI Feedback
- Improvement Suggestions

---

# 📁 Folder Structure

```
AI-Interview-Practice-Partner/

│

├── app.py

├── requirements.txt

├── README.md

├── assets/

├── reports/

├── modules/

│ ├── prompts.py

│ ├── feedback.py

│ ├── report_generator.py

│ ├── evaluator.py

│ ├── utils.py

│

├── database/

│ └── interview.db

│

└── images/
```

---

# 🌟 Future Enhancements

- AI Avatar Interviewer
- Face Expression Analysis
- Eye Contact Detection
- Live Coding Interview
- Interview History
- Cloud Deployment
- Multi-language Support
- Mobile Application
- Leaderboard
- Interview Analytics

---

# 👩‍💻 Author

**Moniha**

Artificial Intelligence & Machine Learning Engineer

---

# 📜 License

This project is developed for educational, research, and portfolio purposes.

---

# ⭐ Support

If you found this project useful, please consider giving it a ⭐ on GitHub.

Thank you for visiting this project!