from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq
from db_config import get_last_used_connection, init_database
import streamlit as st

# ---------------- LOGIN SYSTEM ---------------- #
def login():
    st.title("🔐 Login to Chatbot")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    roles = {
        "admin": "admin",
        "manager": "manager",
        "analyst": "analyst",
        "intern": "intern",
    }

    if st.button("Login"):
        if username in roles and password == "test123":  # demo auth
            st.session_state.user = username
            st.session_state.role = roles[username]
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Invalid credentials")

# ---------------- SQL CHAIN ---------------- #
def get_sql_chain(db):
    template = """
    You are a data analyst at a company. You are interacting with a user who is asking you questions about the company's database.
    Based on the table schema below, write a SQL query that would answer the user's question. Take the conversation history into account.
    
    <SCHEMA>{schema}</SCHEMA>
    
    Conversation History: {chat_history}
    
    Write only the SQL query and nothing else. Do not wrap the SQL query in any other text, not even backticks.
    
    For example:
    Question: which 3 artists have the most tracks?
    SQL Query: SELECT ArtistId, COUNT(*) as track_count FROM Track GROUP BY ArtistId ORDER BY track_count DESC LIMIT 3;
    Question: Name 10 artists
    SQL Query: SELECT Name FROM Artist LIMIT 10;
    
    Your turn:
    
    Question: {question}
    SQL Query:
    """
    prompt = ChatPromptTemplate.from_template(template)
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.0)

    def get_safe_schema(_):
        return db.get_table_info()[:3000]

    return (
        RunnablePassthrough.assign(schema=get_safe_schema)
        | prompt
        | llm
        | StrOutputParser()
    )

# ---------------- RESPONSE GENERATOR ---------------- #
def get_response(user_query, db, chat_history):
    sql_chain = get_sql_chain(db)
    template = """
    You are a data analyst at a company. You are interacting with a user who is asking you questions about the company's database.
    Based on the table schema below, question, sql query, and sql response, write a natural language response.
    and if ask something top 5 rows of ablum then response in excel tabular format. and if ask something 
    like tables name and gives all the tables name in a list format.
    don't give any sql query in response.
    <SCHEMA>{schema}</SCHEMA>

    Conversation History: {chat_history}
    SQL Query: <SQL>{query}</SQL>
    User question: {question}
    SQL Response: {response}"""
    prompt = ChatPromptTemplate.from_template(template)
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.0)

    def safe_run_query(vars):
        try:
            result = db.run(vars["query"])
            if isinstance(result, list) and len(result) > 30:
                return result[:30]
            return result
        except Exception as e:
            return f"Error executing query: {str(e)}"

    chain = (
        RunnablePassthrough.assign(query=sql_chain).assign(
            schema=lambda _: db.get_table_info()[:2000],
            response=safe_run_query,
        )
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain.invoke({
        "question": user_query,
        "chat_history": chat_history[-3:]
    })

# ---------------- STREAMLIT APP ---------------- #
load_dotenv()
st.set_page_config(page_title="Chat with Databases", page_icon=":speech_balloon:")

if "logged_in" not in st.session_state or not st.session_state.logged_in:
    login()
    st.stop()

st.title(f"💬 Chatbot (Role: {st.session_state.role})")

# Load last used DB
last_conn_name, conn_details = get_last_used_connection()
if not last_conn_name:
    st.error("⚠️ No last used database found. Please run `db_config.py` first to configure a DB.")
    st.stop()

if "db" not in st.session_state:
    try:
        st.session_state.db = init_database(conn_details)   # ✅ dict support now works
        st.success(f"✅ Connected to {last_conn_name} ({conn_details['db_type']} at {conn_details['host']}:{conn_details['port']}/{conn_details['database']})")
    except Exception as e:
        st.error(f"❌ Failed to connect: {str(e)}")
        st.stop()

# Chat handling
if st.button("🧹 Clear Chat"):
    st.session_state.chat_history = [
        AIMessage(content=f"Hi {st.session_state.user}! I'm connected to **{last_conn_name}** DB. How can I help?")
    ]
    st.rerun()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        AIMessage(content=f"Hi {st.session_state.user}! I'm connected to **{last_conn_name}** DB. How can I help?")
    ]

for message in st.session_state.chat_history:
    with st.chat_message("AI" if isinstance(message, AIMessage) else "Human"):
        st.markdown(message.content)

user_query = st.chat_input("Type a message...")
if user_query:
    st.session_state.chat_history.append(HumanMessage(content=user_query))
    with st.chat_message("Human"):
        st.markdown(user_query)

    with st.chat_message("AI"):
        response = get_response(user_query, st.session_state.db, st.session_state.chat_history)
        st.markdown(response)
        st.session_state.chat_history.append(AIMessage(content=response))
