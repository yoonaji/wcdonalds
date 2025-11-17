import os
import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List # List는 이제 response_model에서만 사용됩니다.
from openai import AsyncOpenAI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI()

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    if not client.api_key:
        raise ValueError("OPENAI_API_KEY가 설정되지 않았습니다.")
except Exception as e:
    print(f"OpenAI 클라이언트 초기화 실패: {e}")

# --- 변경된 부분 (시작) ---

# 사용자가 설정할 프롬프트를 리스트가 아닌 단일 문자열로 저장
user_defined_prompt: str = ""

class SetPromptRequest(BaseModel): # 이름 변경 (Prompts -> Prompt)
    """프롬프트 설정을 위한 요청 모델"""
    prompt: str # 리스트(List[str])에서 단일 문자열(str)로 변경

class ComplainRequest(BaseModel):
    complain: str

class ComplainResponseItem(BaseModel):
    prompt: str
    answer: str

@app.post("/api/set_prompts")
async def set_prompts(request: SetPromptRequest): # 모델 변경
    """
    사용자로부터 단일 프롬프트를 받아 글로벌 변수에 저장합니다.
    컴플레인 요청 전에 반드시 먼저 호출되어야 합니다.
    """
    global user_defined_prompt # 글로벌 변수 이름 변경
    user_defined_prompt = request.prompt # 'prompts'가 아닌 'prompt' 사용
    
    print(f"새로운 프롬프트 설정됨: {user_defined_prompt}") # 로그 확인용
    
    return {"message": "프롬프트가 성공적으로 설정되었습니다."}


@app.post("/api/complain", response_model=ComplainResponseItem) # response_model 변경 (List 제거)
async def submit_complain(request: ComplainRequest):
    """
    사용자의 컴플레인(complain)을 받아, 
    /api/set_prompts를 통해 *미리 저장된* 단일 시스템 프롬프트로 OpenAI API를 호출하고
    그 결과 1개를 반환합니다.
    """
    
    # 프롬프트가 먼저 설정되었는지 확인
    if not user_defined_prompt: # 글로벌 변수 이름 변경
        raise HTTPException(
            status_code=400, 
            detail="프롬프트가 설정되지 않았습니다. /api/set_prompts를 먼저 호출하여 프롬프트를 설정해주세요."
        )

    # tasks 리스트와 asyncio.gather가 더 이상 필요 없음
    try:
        # get_openai_response 함수를 직접 호출
        result = await get_openai_response(user_defined_prompt, request.complain)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenAI API 처리 중 오류 발생: {str(e)}")

# --- 변경된 부분 (끝) ---


async def get_openai_response(system_prompt: str, user_complain: str) -> ComplainResponseItem:
    """
    지정된 system_prompt와 user_complain을 사용해 
    OpenAI Chat Completion API를 비동기로 호출합니다.
    (이 함수는 변경할 필요가 없었습니다.)
    """
    try:
        chat_completion = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_complain}
            ]
        )
        
        answer = chat_completion.choices[0].message.content
        
        return ComplainResponseItem(prompt=system_prompt, answer=answer)
    
    except Exception as e:
        print(f"OpenAI API 호출 오류 (Prompt: {system_prompt}): {e}")
        return ComplainResponseItem(prompt=system_prompt, answer=f"API 호출 중 오류 발생: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    # uvicorn.run(app, host="127.0.0.1", port=8000, reload=True) # app 객체를 직접 전달
    uvicorn.run("complain:app", host="127.0.0.1", port=8000, reload=True) # 파일 이름이 complain.py라고 가정