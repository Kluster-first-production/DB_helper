# 💬 Chat with Databases (Streamlit + LangChain + Groq)

This project is an **AI-powered chatbot** that allows users to interact with databases (MySQL, PostgreSQL, MSSQL, Oracle) in natural language.  
It uses **LangChain**, **Groq LLM**, and **Streamlit** for a simple and powerful interface.  

---

## 🚀 Features
- 🔐 **Login System** with role-based access (admin, manager, analyst, intern).  
- ⚙️ **Database Config Panel** to connect to MySQL, PostgreSQL, MSSQL, or Oracle.  
- 💡 **Natural Language to SQL**: Ask questions in plain English → get SQL queries + results.  
- 📊 **Smart Responses**:
  - Lists tables in database if asked.
  - Returns data in tabular format if user requests rows.
  - Limits long results for readability.  
- 🧹 **Saved Connections** in `db_connections.json` (local only, ignored in GitHub).  

---

## 🛠️ Tech Stack
- [Python 3.9+](https://www.python.org/)  
- [Streamlit](https://streamlit.io/)  
- [LangChain](https://www.langchain.com/)  
- [Groq](https://groq.com/) (LLM API)  
- [SQLAlchemy](https://www.sqlalchemy.org/)  
- Database drivers: MySQL, PostgreSQL, MSSQL, Oracle  

---

## 📂 Project Structure
w