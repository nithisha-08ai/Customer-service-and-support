import os
import json
import google.generativeai as genai
from typing import Dict, Any

API_KEY = os.environ.get("GEMINI_API_KEY")
if API_KEY:
    genai.configure(api_key=API_KEY)

def extract_issue_and_resolution(text: str) -> Dict[str, Any]:
    """Extracts main problem and resolution from a raw ticket."""
    if not API_KEY:
        # Provide fallback extraction for local dev without API key
        return {
            "main_problem": "Simulated extracted problem",
            "resolution_steps": "Simulated resolution steps"
        }
    
    prompt = f"""
    Analyze the following customer support ticket/conversation.
    Extract the core "main problem" preventing the customer from succeeding.
    Extract the "resolution steps" that the support agent provided.
    Respond with valid JSON only, using keys "main_problem" and "resolution_steps".

    Ticket Content:
    {text}
    """
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
        return json.loads(raw_text)
    except Exception as e:
        print(f"Error during LLM extraction: {e}")
        return {
            "main_problem": "Error extracting problem",
            "resolution_steps": "Error extracting resolution"
        }

import re

def generate_knowledge_base_article(cluster_name: str, tickets_context: list[Dict[str, str]]) -> Dict[str, Any]:
    """Generates a structured HTML KB article based on clustered tickets."""
    if not API_KEY:
        simulated_html = f"""<!DOCTYPE html>
<html>
<head>
  <title>How to fix: {cluster_name}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px auto; max-width: 800px; line-height: 1.6; color: #333; }}
    h1 {{ color: #2c3e50; border-bottom: 2px solid #eee; padding-bottom: 10px; }}
    h2 {{ color: #34495e; margin-top: 30px; }}
    ul {{ background: #f9f9f9; padding: 20px 40px; border-radius: 8px; }}
    li {{ margin-bottom: 10px; }}
    .faq-q {{ font-weight: bold; color: #2c3e50; }}
  </style>
</head>
<body>
  <article>
    <header>
      <h1>How to fix: {cluster_name}</h1>
    </header>
    <section>
      <h2>Problem Description</h2>
      <p>Simulated users are experiencing problems with {cluster_name}.</p>
    </section>
    <section>
      <h2>Cause</h2>
      <p>This is caused by a simulated conflict.</p>
    </section>
    <section>
      <h2>Solution</h2>
      <ul>
        <li>Step 1: Check your settings.</li>
        <li>Step 2: Restart the application.</li>
      </ul>
    </section>
    <section>
      <h2>FAQs</h2>
      <p class="faq-q">Q: What is this?</p>
      <p>A: Simulated FAQ.</p>
    </section>
  </article>
</body>
</html>"""
        return {"title": f"How to fix: {cluster_name}", "html_content": simulated_html}
    
    context_str = "\n\n".join([
        f"Ticket {i+1}:\nProblem: {t.get('main_problem')}\nResolution: {t.get('resolution_steps')}"
        for i, t in enumerate(tickets_context)
    ])
    
    prompt = f"""
You are an AI system that converts resolved customer support conversations into well-structured HTML knowledge base articles.

Task:
Analyze the following customer support conversations that share the same root cause (Theme: {cluster_name}) and generate a complete, clean, and responsive HTML article.

Instructions:
1. Understand the Conversations: Identify the main customer issue, extract the root cause, and extract the final solution.
2. Generate Structured Content with the following sections:
   - Title
   - Problem Description
   - Cause
   - Step-by-Step Solution
   - FAQs (2–3 questions)
   - Tags/Keywords (can be small badges at the bottom)
3. HTML Requirements:
   - Use semantic HTML5 tags (<article>, <section>, <header>, <ul>, etc.)
   - Include proper headings (<h1>, <h2>, <h3>)
   - Use bullet points for steps
   - Add inline CSS or a internal <style> block for readability and a modern, responsive layout (Arial or similar, good line-height, max-width, colors like #2c3e50).
   - Ensure mobile-friendly layout
4. Content Guidelines:
   - Use simple and clear language
   - Keep it professional and user-friendly
   - Do not include any personal or sensitive data
5. Output Format:
   - Return ONLY valid HTML code. No explanations outside the HTML.
   - Start with <!DOCTYPE html>.
   - Ensure code is clean and properly indented.

Conversations context:
{context_str}
    """
    
    try:
        model = genai.GenerativeModel('gemini-1.5-pro')
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        
        # Remove markdown code block wrapping if the LLM adds it
        if raw_text.startswith("```html"):
            raw_text = raw_text[7:]
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:]
            
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
            
        raw_text = raw_text.strip()
        
        # Extract title from HTML
        title = cluster_name
        title_match = re.search(r'<title>(.*?)</title>', raw_text, re.IGNORECASE)
        if title_match:
            title = title_match.group(1)
        else:
            h1_match = re.search(r'<h1>(.*?)</h1>', raw_text, re.IGNORECASE)
            if h1_match:
                title = h1_match.group(1)
                
        return {
            "title": title,
            "html_content": raw_text
        }
    except Exception as e:
        print(f"Error during LLM Generation: {e}")
        return {
            "title": "Error generating article",
            "html_content": "<p>Error generating HTML content.</p>"
        }
