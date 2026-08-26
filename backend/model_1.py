from langgraph.graph import StateGraph, START, END 

from dotenv import load_dotenv
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
import os

load_dotenv()

from langchain_nvidia_ai_endpoints import ChatNVIDIA

llm = ChatNVIDIA(
  model="deepseek-ai/deepseek-v4-flash-0731",
  api_key=os.getenv("NVIDIA_API_KEY"), 
  temperature=1,
  top_p=0.95,
  max_tokens=8192,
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
