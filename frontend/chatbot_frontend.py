import streamlit as st
# from chatbot_backend import workflow, model, retrieve_all_threads, insert_thread, get_thread_name 
from langchain_core.messages import HumanMessage, AIMessage
import uuid
import requests





# ---------------------- Functions -----------------

def generate_thread_id():
    API_THREAD_ID = "http://localhost:8000/generate_thread_id"
    thread_id = requests.post(API_THREAD_ID)  # Call the API to generate a new thread ID
    return thread_id.json()['thread_id']  # return string



def add_new_note():
    st.session_state['message'] = []
    st.session_state["last_added_thread"] = st.session_state["thread_id"]
    st.session_state['thread_id'] = generate_thread_id()



def reset_chat():
    st.session_state['message'] = []





def get_thread_dict():
    API_GET_ALL_THREADS = "http://localhost:8000/{user_id}/thread_list".format(user_id=st.session_state['user_id'])
    try:
        list_= requests.post(API_GET_ALL_THREADS).json()['list']
        if isinstance(list_,list):
            return list_
        else:
            list_=[]
            return list_
    except:
        list_=[]
        return list_

# # ---------------------- Sidebar -----------------

st.sidebar.title('ChatBot')
if "user_id" not in st.session_state:
    st.session_state["user_id"] = ""

# Sidebar input



st.session_state['user_id'] = st.sidebar.text_input("Enter User ID:")

one, two = st.sidebar.columns(2)
with one:
    if st.button("Set User ID"):
         st.session_state['thread_history'] = get_thread_dict()


if st.session_state['user_id'] != "":

    with two:
        if st.button('Add New Note'):
            if st.session_state.get('message'):
                add_new_note()

    st.sidebar.subheader('Note History')

    if 'thread_history' not in st.session_state:
            st.session_state['thread_history'] = get_thread_dict()

    # # ---------------------- Session Initialization -----------------

    if 'message' not in st.session_state:
        st.session_state['message'] = []

    if 'thread_id' not in st.session_state:
        st.session_state['thread_id'] = generate_thread_id()

    if 'thread_history' not in st.session_state:
        st.session_state['thread_history'] = get_thread_dict()


    if "last_added_thread" not in st.session_state:
        st.session_state["last_added_thread"] = None



    # Only add when thread_id changes AND it's not already in history
    if st.session_state["last_added_thread"] and not any(st.session_state["last_added_thread"] == thread["key"] for thread in st.session_state["thread_history"]):

        API_INSERT_THREAD = "http://localhost:8000/insert_thread/{user_id}/{thread_id}".format(user_id=st.session_state["user_id"], thread_id=st.session_state["last_added_thread"])
        response = requests.get(API_INSERT_THREAD).json()
        try:
            name = response['name']
            key = response['thread_id']
            status = response['status']
        except:
            name = "Error"
            key = "Error"
            status = "Error"

        st.session_state["thread_history"].append({
            "name": name,
            "key": key
        })

        st.session_state["last_added_thread"] = None




    # # ---------------------- Sidebar Thread Buttons -----------------

    #XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

    for thread in st.session_state['thread_history']:
        if st.sidebar.button(thread.get('name', 'No Name').replace('"','')[:25], key=str(thread['key'])):
            
            API_LOAD_CONVERSATION = "http://localhost:8000/history/{user_id}/{thread_id}".format(user_id=st.session_state['user_id'], thread_id=thread.get('key'))
            response = requests.get(API_LOAD_CONVERSATION).json()['history']
            reset_chat()
            for message in response:
                if message['type'] == 'human':
                    role = 'user'
                elif message['type'] == 'ai':
                    role = 'assistant'
                st.session_state['message'].append({'role': role, 'content': message['content']})
            st.session_state['thread_id'] = thread['key']



    # # ---------------------- Chat Config -----------------

    CONFIG = {
        "configurable": {
            "thread_id": st.session_state['thread_id']
        },
        "metadata": {
            "thread_id": st.session_state['thread_id']
        },
        "run_name:": "Chatbot Streamlit"
    }

    # # ---------------------- Display Messages -----------------

    for message in st.session_state['message']:
        with st.chat_message(message['role']):
            st.write(message['content'])

    # # ---------------------- Chat Input -----------------
    

    API_URL_CHAT_LLM = "http://localhost:8000/{user_id}/chat/stream"

    user_query = st.chat_input("Type your query...")

    if user_query:
        # Save user message
        st.session_state["message"].append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.write(user_query)

        # Stream response from FastAPI backend
        with st.chat_message("assistant"):
            response_container = st.empty()
            collected = ""

            with requests.post(
                API_URL_CHAT_LLM.format(user_id=st.session_state['user_id']),  # pass user_id dynamically if needed
                json={"thread_id": st.session_state['thread_id'], "message": user_query},
                stream=True,
            ) as r:
                for chunk in r.iter_lines(decode_unicode=True):
                    if chunk:
                        if chunk != "[END]":
                            collected += chunk
                            response_container.write(chunk)
                        else:
                            break

            ai_message = collected
        st.session_state['message'].append({'role': 'assistant', 'content': ai_message})








# if user_query:
#     # Store user query
#     st.session_state['message'].append({'role': 'user', 'content': user_query})
#     with st.chat_message('user'):
#         st.write(user_query)

#     # Stream AI response
#     with st.chat_message('assistant'):
        
#         response_container = st.empty()
#         collected = ""

#         for message, meta in workflow.stream(
#             {'message': HumanMessage(content=f"{user_query} (in 3 words)")},
#             config=CONFIG,
#             stream_mode='messages'
#         ):
#             if isinstance(message, AIMessage):
#                 collected += message.content
#                 response_container.write(collected)

#         ai_message = collected

    # Save AI response