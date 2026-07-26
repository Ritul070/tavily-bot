import streamlit as st
import google.generativeai as genai
import requests

# =====================================================
# CONFIGURATION
# =====================================================

API_KEY = st.secrets["API_KEY"]
TAVILY_API_KEY = st.secrets["TAVILY_API_KEY"]

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")

# =====================================================
# STREAMLIT PAGE
# =====================================================

st.set_page_config(
    page_title="AI Research Agent",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 AI Research Agent")

# =====================================================
# CHAT HISTORY
# =====================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# =====================================================
# WEB SEARCH TOOL
# =====================================================

def search_web(query):

    try:
        url = "https://api.tavily.com/search"

        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "advanced",
            "max_results": 5,
            "include_answer": True
        }

        response = requests.post(url, json=payload)

        # Raise an exception if the request failed (4xx or 5xx)
        response.raise_for_status()

        data = response.json()

        combined_text = ""

        if "answer" in data:
            combined_text += f"Summary:\n{data['answer']}\n\n"

        if "results" in data:
            combined_text += "Sources:\n\n"

            for result in data["results"]:
                combined_text += (
                    f"Title: {result.get('title', '')}\n"
                    f"URL: {result.get('url', '')}\n"
                    f"Content: {result.get('content', '')}\n\n"
                )

        return combined_text

    except Exception as e:
        print(e)  # For debugging in terminal
        return "I encountered an error while searching the web. Please try rephrasing your question."

# =====================================================
# USER INPUT
# =====================================================




if prompt := st.chat_input("Enter your question?"):
    
    
    if prompt == (" "):
        st.warning("Please enter a valid question.")
        st.stop()

    # Store user message
    else:
        
        st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    # Assistant response
    with st.chat_message("assistant"):

        with st.spinner("Researching..."):

            # --------------------------------------------
            # STEP 1: Search the web
            # --------------------------------------------
            context = search_web(prompt)

            # --------------------------------------------
            # STEP 2: System Prompt
            # --------------------------------------------
            system_prompt = """
You are a senior research analyst.

Read the provided context carefully.

Write a detailed research report.

Requirements:

- Use headings.
- Use bullet points.
- Explain clearly.
- Mention important facts.
- Compare information when appropriate.
- Cite the provided sources.
- If the context is insufficient, clearly mention that.
"""

            # --------------------------------------------
            # STEP 3: Final Prompt
            # --------------------------------------------
            final_prompt = f"""
SYSTEM:

{system_prompt}

CONTEXT:

{context}

USER QUESTION:

{prompt}
"""

            # --------------------------------------------
            # STEP 4: Gemini
            # --------------------------------------------
            response = model.generate_content(final_prompt)

            answer = response.text

            st.markdown(answer)

    # Save assistant message
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer
        }
    )
    
