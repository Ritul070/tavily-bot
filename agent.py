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
        return "I encountered an error while searching the web. Please try rephrasing your question."

# =====================================================
# USER INPUT & ROUTING LOGIC
# =====================================================

if prompt := st.chat_input("Enter your question?"):
    
    # Task 1: Proper Empty Input Validation
    if not prompt.strip():
        st.warning("Please enter a valid question.")
        st.stop()

    # Save user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Assistant response
    with st.chat_message("assistant"):
        
        # STEP 1: The Intent Router
        # Ask LLM if web search is required
        router_prompt = f"""
        You are a routing agent. Does the following user query require a live web search to answer?
        Query: "{prompt}"
        Reply with ONLY 'YES' or 'NO'.
        """
        
        with st.spinner("Analyzing question..."):
            router_response = model.generate_content(router_prompt).text.strip().upper()

        # STEP 2: Execution based on Router decision
        if "YES" in router_response:
            # Needs Web Search -> Use Analyst Persona
            with st.spinner("Researching the web..."):
                context = search_web(prompt)
                
                system_prompt = """
                You are a senior research analyst.
                Read the provided context carefully.
                Write a detailed research report.
                Requirements:
                - Use headings.
                - Use bullet points.
                - Explain clearly.
                - Cite the provided sources.
                - If the context is insufficient, clearly mention that.
                """
                
                final_prompt = f"""
                SYSTEM:
                {system_prompt}
                
                CONTEXT:
                {context}
                
                USER QUESTION:
                {prompt}
                """
                
                response = model.generate_content(final_prompt)
                answer = response.text
                
        else:
            # Does NOT need Web Search -> Simple Short Answer
            with st.spinner("Thinking..."):
                simple_prompt = f"""
                You are a helpful, concise AI assistant. 
                Answer the user's query in 1-2 sentences. Do not use bullet points or write a report.
                
                User Query: {prompt}
                """
                response = model.generate_content(simple_prompt)
                answer = response.text

        st.markdown(answer)

    # Save assistant message
    st.session_state.messages.append({"role": "assistant", "content": answer})
