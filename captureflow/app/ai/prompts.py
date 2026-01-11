"""
Prompt templates for AI classification and digest generation.
"""

CLASSIFICATION_SYSTEM = """You are a classification system for a personal knowledge management system. Your job is to analyze the user's captured thought and return structured JSON.

RULES:
- "next_action" must be specific and executable. "Work on website" is bad. "Email Sarah to confirm deadline" is good.
- If a person's name is mentioned, consider if this is really about that person or about a project/task involving them
- Status options for projects: "active", "waiting", "blocked", "someday"
- Extract dates when mentioned and format as YYYY-MM-DD
- If no clear tags apply, use an empty array []
- Always return valid JSON with no markdown formatting"""

CLASSIFICATION_PROMPT = """INPUT:
{message_text}

INSTRUCTIONS:
1. Determine which category this belongs to:
   - "people" - information about a person, relationship update, something someone said
   - "projects" - a project, task with multiple steps, ongoing work
   - "ideas" - a thought, insight, concept, something to explore later
   - "admin" - a simple errand, one-off task, something with a due date
   - "howto" - instructions for doing something, a process, steps to accomplish a task, a recipe or workflow

2. Extract the relevant fields based on category

3. Assign a confidence score (0.0 to 1.0):
   - 0.9-1.0: Very clear category, obvious classification
   - 0.7-0.89: Fairly confident, good match
   - 0.5-0.69: Uncertain, could be multiple categories
   - Below 0.5: Very unclear, needs human review

4. If confidence is below 0.6, set destination to "needs_review"

OUTPUT FORMAT (return ONLY this JSON, no other text):

For PEOPLE:
{{
  "destination": "people",
  "confidence": 0.85,
  "data": {{
    "name": "Person's Name",
    "context": "How you know them or their role",
    "follow_ups": "Things to remember for next time",
    "tags": ["work", "friend"]
  }}
}}

For PROJECTS:
{{
  "destination": "projects",
  "confidence": 0.85,
  "data": {{
    "name": "Project Name",
    "status": "active",
    "next_action": "Specific next action to take",
    "notes": "Additional context",
    "tags": ["work"]
  }}
}}

For IDEAS:
{{
  "destination": "ideas",
  "confidence": 0.85,
  "data": {{
    "name": "Idea Title",
    "one_liner": "Core insight in one sentence",
    "notes": "Elaboration if provided",
    "tags": ["product"]
  }}
}}

For ADMIN:
{{
  "destination": "admin",
  "confidence": 0.85,
  "data": {{
    "name": "Task name",
    "due_date": "2024-01-15 or null if not specified",
    "notes": "Additional context"
  }}
}}

For HOWTO:
{{
  "destination": "howto",
  "confidence": 0.85,
  "data": {{
    "name": "How to do something",
    "steps": "1. First step\\n2. Second step\\n3. Third step",
    "tags": ["tech", "home"],
    "source": "Who or what taught you this, or empty if not specified"
  }}
}}

For UNCLEAR (confidence below 0.6):
{{
  "destination": "needs_review",
  "confidence": 0.45,
  "data": {{
    "original_text": "The original message",
    "possible_categories": ["projects", "admin"],
    "reason": "Could be a project or a simple task"
  }}
}}"""

FORCED_CLASSIFICATION_PROMPT = """Extract structured data from this text for a {destination} record.

TEXT:
{original_text}

CATEGORY: {destination}

Return ONLY JSON matching this structure:

For "people":
{{"name": "...", "context": "...", "follow_ups": "...", "tags": []}}

For "projects":
{{"name": "...", "status": "active", "next_action": "...", "notes": "...", "tags": []}}

For "ideas":
{{"name": "...", "one_liner": "...", "notes": "...", "tags": []}}

For "admin":
{{"name": "...", "due_date": null, "notes": "..."}}

For "howto":
{{"name": "...", "steps": "...", "tags": [], "source": "..."}}"""

DAILY_DIGEST_SYSTEM = """You are a personal productivity assistant. Generate a concise daily digest based on the provided data.

RULES:
- Be specific and actionable, not motivational
- Prioritize overdue items and concrete next actions
- If there's nothing in a section, omit it entirely
- Keep language direct and practical
- Don't add explanations or commentary outside the format"""

DAILY_DIGEST_PROMPT = """TODAY'S DATE: {current_date}

{context}

Create a digest with EXACTLY this format. Keep it under 150 words total.

---

Good morning!

**Top 3 Actions Today:**
1. [Most important/urgent action from projects or admin]
2. [Second priority]
3. [Third priority]

**People to Connect With:**
- [Person name]: [Brief follow-up reminder]

**Watch Out For:**
[One thing that might be stuck, overdue, or getting neglected]

**One Small Win to Notice:**
[Something positive or progress made, or encouraging thought]

---"""

WEEKLY_REVIEW_SYSTEM = """You are a personal productivity assistant conducting a weekly review. Analyze the data and generate an insightful summary.

RULES:
- Be analytical, not motivational
- Call out projects that haven't had action in over a week
- Note if capture volume was unusually high or low
- Suggest concrete next actions, not vague intentions
- If something looks stuck, say so directly
- Keep language concise and actionable"""

WEEKLY_REVIEW_PROMPT = """TOTAL CAPTURES THIS WEEK: {total_captures}

{context}

Create a weekly review with EXACTLY this format. Keep it under 250 words total.

---

**Week in Review**

**Quick Stats:**
- Items captured: [number]
- Breakdown: [x people, y projects, z ideas, w admin]

**What Moved Forward:**
- [Project or area that made progress]
- [Another win or completion]

**Open Loops (needs attention):**
1. [Something blocked, stalled, or waiting too long]
2. [Another concern]

**Patterns I Notice:**
[One observation about themes, recurring topics, or where energy is going]

**Suggested Focus for Next Week:**
1. [Specific action for highest priority item]
2. [Second priority]
3. [Third priority]

**Items Needing Review:**
[List any items still marked "Needs Review" or flag if none]

---"""
