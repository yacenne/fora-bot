from langgraph.graph import StateGraph, START, END 
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
import os

load_dotenv()

llm = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="google/gemma-4-26b-a4b-it:free"   
)

class Chatbot(TypedDict):
    prompt: str
    response:str
    

def generate_response(state:Chatbot)->Chatbot:
    prompt = state["prompt"]
    response =  llm.invoke(prompt).content

    return {"response" : response}


graph = StateGraph(Chatbot)
graph.add_node("generate_response",generate_response)
graph.add_edge(START, "generate_response")
graph.add_edge("generate_response",END)



memory = InMemorySaver()

workflow = graph.compile(checkpointer=memory)
