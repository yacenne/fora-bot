from fastapi.responses import StreamingResponse
from fastapi import FastAPI
from pydantic import BaseModel
from model_1 import workflow
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*", 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PromptIn(BaseModel):
    prompt: str


async def generate_stream(prompt:str):
     config = {"configurable":{"thread_id":"default-thread"}}

     async for msg,metadata in workflow.astream(
        {"prompt":prompt},
        config = config, 
        stream_mode = "messages"
     ):


        if msg.content :
            yield msg.content






@app.post("/chat")
async def chat(input_text: PromptIn):
    
    return StreamingResponse(

        generate_stream(input_text.prompt), media_type = "text/plain"
        
    )

