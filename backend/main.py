from fastapi import FastAPI
from pydantic import BaseModel
from model_1 import workflow
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://fora-bot-v2.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



class PromptIn(BaseModel):
    prompt: str

 

@app.post("/chat")
async def chat(input_text: PromptIn):
    response = workflow.invoke({"prompt" : input_text.prompt},config={"configurable": {"thread_id": "default-thread"}})
    return {"response" : response.get("response", "")}

