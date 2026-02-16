
# Prompt-to-Query 🚀

An AI-powered **Text-to-SQL FastAPI service** using [Ollama](https://ollama.com/) and [LangChain](https://www.langchain.com/).  
This project allows you to connect to a MySQL database, inspect schema, and convert **natural language prompts into SQL queries**.

---

## 📂 Project Structure

```

prompt-to-query/
│── main.py               # FastAPI entry point
│── config.py             # Global configuration & env loader
│── requirements.txt      # Dependencies
│── readme.md             # Documentation
│── .env                  # Environment variables
│
├── models/               # Pydantic models & DB helpers
│   ├── query.py
│   ├── connection\_models.py
│   └── database.py
│
├── routes/               # API route definitions
│   ├── ai\_sql\_routes.py
│   └── connection\_routes.py
│
├── services/             # Business logic (AI + Ollama + LangChain)
│   ├── ollama\_service.py
│   └── langchain\_service.py
│
├── utils/                # Utility functions
│   └── db\_utils.py
│
├── templates/            # HTML frontend
│   └── index.html
│
└── static/               # Static assets
├── css/
├── js/
└── uploads/

````

---

## ⚙️ Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/prompt-to-query.git
   cd prompt-to-query
````

2. **Create a virtual environment**

   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS/Linux
   venv\Scripts\activate      # Windows
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Set environment variables**
   Create a `.env` file in the project root:

   ```env
   OLLAMA_MODEL=mistral
   DB_TIMEOUT=5
   ```

---

## 🚀 Running the App

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

* API Docs → [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* Frontend → [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 🧩 Features

* Test MySQL connections
* List databases & tables
* Inspect schema (columns, keys, relationships)
* Generate SQL queries from **natural language**
* Execute **safe SELECT queries only**
* Download database schema as JSON
* Web frontend (static index.html)

---

## 🔮 Future Improvements

* Add Postgres support
* Expand LangChain usage (agents, memory, tools)
* Better query validation
* Docker support

```

---

⚡Now you have:
- `requirements.txt` → ready to `pip install`
- `README.md` → full docs for setup, usage, and future improvements  

Do you also want me to generate a **ready-to-use `.env.example`** file so teammates can copy it quickly?
```
