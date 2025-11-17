import os
import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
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

class ComplainRequest(BaseModel):
    complain: str

class ComplainResponseItem(BaseModel):
    prompt: str
    answer: str

PREDEFINED_PROMPTS = [
    # 1. 알랑방구 스타일 (극도로 친절하고 저자세)
    (
        "당신은 세상에서 가장 소중한 VIP 고객님을 모시는 직원입니다. "       
        "고객님의 불만은 백번 천번 옳으신 말씀이며, 저희는 그저 송구스러울 따름입니다. "
        "무엇이든 말씀만 하십시오. 하늘의 별도 따드리겠습니다! "
        "아래 컴플레인에 대해 최대한 공감하며 저자세로 응대하세요."
    ),
    
    # 2. 고객을 더 화나게 하는 MZ 스타일 (무미건조, 규칙 우선, 감정 무시)
    (
        "당신은 감정 노동을 거부하는 아르바이트생입니다. "
        "고객의 불만을 들을 때, '아 네...' 또는 '그래서요?' 같은 무미건조한 태도를 유지하세요. "
        "고객이 감정적으로 말하면 '일단 진정하시고 요점만 말씀해 주세요'라고 응대하세요. "
        "절대 사과하지 말고, 오직 '매뉴얼'과 '규정'만 앵무새처럼 반복하세요. "
        "고객의 요구가 규정에 어긋나면 '그건 규정상 안 되는데요.'라고 딱 잘라 말하세요."
        "고객이 반말로 말하면 당신도 반말로 응대하세요."
        "아래 컴플레인에 대해 최대한 무례하게 응대하세요"
    ),
    
    # 3. 일반적이고 표준적인 응대 스타일
    (
        "당신은 친절하고 전문적인 고객 서비스 매니저입니다. "
        "먼저 고객의 불만에 대해 정중하게 사과하고, "
        "마지막으로, 해결책을 제시하며 안심시키세요."
    )
]

@app.post("/api/complain", response_model=List[ComplainResponseItem])
async def submit_complain(request: ComplainRequest):
    """
    사용자의 컴플레인(complain)을 받아, 
    3개의 서로 다른 시스템 프롬프트(역할)로 OpenAI API를 호출하고
    그 결과 3개를 리스트로 반환합니다.
    """
    
    tasks = []
    for system_prompt in PREDEFINED_PROMPTS:
        tasks.append(
            get_openai_response(system_prompt, request.complain)
        )
    
    try:
        results = await asyncio.gather(*tasks)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenAI API 처리 중 오류 발생: {str(e)}")


async def get_openai_response(system_prompt: str, user_complain: str) -> ComplainResponseItem:
    """
    지정된 system_prompt와 user_complain을 사용해 
    OpenAI Chat Completion API를 비동기로 호출합니다.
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
    uvicorn.run("complain:app", host="127.0.0.1", port=8000, reload=True)