from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase
import streamlit as st
from urllib.parse import quote_plus
import json
import os

DB_CONFIG_FILE = "db_connections.json"

# ---------------- DATABASE INIT ---------------- #
def init_database(*args, **kwargs) -> SQLDatabase:
    """
    Can be called either with:
      init_database(db_type, user, password, host, port, database)
    OR
      init_database(conn_dict)
    """
    if len(args) == 1 and isinstance(args[0], dict):
        conn = args[0]
        db_type = conn["db_type"]
        user = conn["user"]
        password = conn["password"]
        host = conn["host"]
        port = conn["port"]
        database = conn["database"]
    else:
        db_type, user, password, host, port, database = args

    safe_password = quote_plus(password)
    uri_map = {
        "mysql": f"mysql+mysqlconnector://{user}:{safe_password}@{host}:{port}/{database}",
        "postgresql": f"postgresql+psycopg2://{user}:{safe_password}@{host}:{port}/{database}",
        "mssql": f"mssql+pyodbc://{user}:{safe_password}@{host}:{port}/{database}?driver=ODBC+Driver+17+for+SQL+Server",
        "oracle": f"oracle+cx_oracle://{user}:{safe_password}@{host}:{port}/?service_name={database}"
    }
    return SQLDatabase.from_uri(uri_map[db_type])

# ---------------- JSON SAVE/LOAD ---------------- #
def save_connection(name, db_type, host, port, user, password, database):
    """Save DB connection details to JSON file and mark as last_used"""
    connection = {
        "db_type": db_type,
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
        "last_used": True
    }

    if os.path.exists(DB_CONFIG_FILE):
        with open(DB_CONFIG_FILE, "r") as f:
            data = json.load(f)
    else:
        data = {}

    # Mark all others as not last_used
    for conn in data.values():
        conn["last_used"] = False

    # Save this one as last_used
    data[name] = connection

    with open(DB_CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)

    return True

def load_connections():
    if os.path.exists(DB_CONFIG_FILE):
        with open(DB_CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}

def get_last_used_connection():
    connections = load_connections()
    for name, details in connections.items():
        if details.get("last_used"):
            return name, details
    return None, None


# ---------------- STREAMLIT UI (Only if run directly) ---------------- #
if __name__ == "__main__":
    load_dotenv()
    st.set_page_config(page_title="DB Config Panel", page_icon=":gear:")

    st.title("🔧 Database Configuration (Engineers Only)")

    db_type = st.selectbox("Database Type", ["mysql", "postgresql", "mssql", "oracle"])
    host = st.text_input("Host", value="localhost")
    default_port = "3306" if db_type == "mysql" else "5432" if db_type == "postgresql" else "1433" if db_type == "mssql" else "1521"
    port = st.text_input("Port", value=default_port)
    user = st.text_input("User", value="root")
    password = st.text_input("Password", type="password", value="Anurag@2016")
    database = st.text_input("Database / Service", value="Chinook")
    name = st.text_input("Connection Name", value=f"{db_type}_{database}")

    if st.button("Connect & Save"):
        with st.spinner(f"Connecting to {db_type}..."):
            try:
                db = init_database(db_type, user, password, host, port, database)
                st.session_state.db = db

                save_connection(name, db_type, host, port, user, password, database)
                st.success(f"✅ Connected to {db_type} database! (Saved as '{name}' and set as last_used)")
            except Exception as e:
                st.error(f"❌ Failed to connect: {str(e)}")

    with st.expander("📂 Saved Connections"):
        saved = load_connections()
        if saved:
            st.json(saved)
        else:
            st.write("No saved connections yet.")
