# AI CRM Assistant

FastAPI application with a professional Jinja2 landing page and a floating chatbot
demo for CRM workflows.

## Local setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Configure local environment values in `.env.local`:

   ```bash
   OPENAI_API_KEY=
   DATABASE_URL=sqlite:///./crm.db
   APP_NAME=AI CRM Assistant
   LOG_LEVEL=INFO
   ```

3. Start the application:

   ```bash
   uvicorn app.main:app --reload
   ```

4. Open the landing page at `http://127.0.0.1:8000/`.

Swagger remains available at `http://127.0.0.1:8000/docs`, but the main demo is
the chatbot on the landing page.

If `OPENAI_API_KEY` is empty, the chatbot uses deterministic demo CRM responses.
When a key is provided, `/api/chat` uses OpenAI for live CRM assistance.
