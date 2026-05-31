# TicketSense

TicketSense is a professional AI-powered customer support ticket classifier. It helps support teams triage incoming messages by identifying category, priority, sentiment, confidence, and a ready-to-copy response template.

The app uses a Flask backend with a transparent rule-based NLP engine. It combines keyword extraction, weighted phrase matching, sentiment cues, and urgency patterns to classify support tickets without requiring an external AI API.

## Features

- Paste or type a customer support ticket for instant analysis
- Classifies tickets into:
  - Billing & Payments
  - Technical Issue
  - Account Management
  - Feature Request
  - Bug Report
  - General Inquiry
  - Cancellation & Refunds
- Displays color-coded category badges
- Calculates priority: Urgent, High, Medium, or Low
- Detects sentiment: Angry, Frustrated, Neutral, or Satisfied
- Shows confidence as a percentage
- Generates a suggested support response template
- Maintains ticket history in a clean table
- Dashboard charts for category breakdown and priority distribution
- Exports ticket history to CSV
- Clears all history
- Dark and light theme toggle with system preference detection
- Saves theme preference in localStorage
- Fully responsive SaaS-style dashboard UI

## Tech Stack

- Backend: Flask
- Classification: Rule-based NLP with keyword extraction and weighted pattern matching
- Frontend: HTML, CSS, Vanilla JavaScript
- Charts: Chart.js
- Fonts: Google Fonts, Inter

## Installation

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the Flask application:

   ```bash
   python app.py
   ```

4. Open the app:

   ```text
   http://127.0.0.1:5000
   ```

## Usage

1. Paste a customer support ticket into the message area.
2. Click **Classify Ticket**.
3. Review the category, priority, sentiment, confidence score, extracted keywords, and suggested response.
4. Copy the generated response if needed.
5. Use the dashboard charts to monitor ticket distribution.
6. Export history to CSV or clear the history from the History section.

## Notes

Ticket history is stored in memory for the running Flask process. Restarting the server clears the history. For production use, connect the history layer to a persistent database such as PostgreSQL or SQLite.
