from fastapi import FastAPI
from pydantic import BaseModel
from model_1 import workflow
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "Welcome to the Fora AI Chatbot Backend! Use /docs to test the API."}


class PromptIn(BaseModel):
    prompt: str

 

@app.post("/chat")
async def chat(input_text: PromptIn):
    response = workflow.invoke({"prompt" : input_text.prompt},config={"configurable": {"thread_id": "default-thread"}})
    return {"response" : response.get("response", "")}

