import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware  # 1. CORS 미들웨어를 임포트합니다.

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

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise EnvironmentError("OPENAI_API_KEY 환경 변수가 설정되지 않았습니다.")

client = OpenAI(api_key=api_key)
llm_model = "gpt-4o" 

RECIPE_CONTEXT = ""
try:
    with open("recipes.txt", "r", encoding="utf-8") as f:
        RECIPE_CONTEXT = f.read()
    if not RECIPE_CONTEXT:
        raise FileNotFoundError
    print("--- 레시피 문서를 성공적으로 로드했습니다. ---")
    print(RECIPE_CONTEXT)
    print("------------------------------------------")
except FileNotFoundError:
    print("경고: 'recipes.txt' 파일을 찾을 수 없거나 비어있습니다.")
    # 파일이 없어도 서버는 실행되게 하되, 컨텍스트는 비어있게 둡니다.
except Exception as e:
    print(f"'recipes.txt' 로드 중 오류 발생: {e}")

POUNDER_CONTEXT = ""
try:
    with open("pounder.txt", "r", encoding="utf-8") as f:
        POUNDER_CONTEXT = f.read()
    if not POUNDER_CONTEXT:
        raise FileNotFoundError
    print("--- 파운더 레시피 문서를 성공적으로 로드했습니다. ---")
    print(POUNDER_CONTEXT)
    print("------------------------------------------")
except FileNotFoundError:
    print("경고: 'pounder.txt' 파일을 찾을 수 없거나 비어있습니다.")
except Exception as e:
    print(f"'pounder.txt' 로드 중 오류 발생: {e}")  

SPICY_CONTEXT = ""
try:
    with open("spicyReceipt.txt", "r", encoding="utf-8") as f:
        SPICY_CONTEXT = f.read()
    if not SPICY_CONTEXT:
        raise FileNotFoundError
    print("--- 스파이시 레시피 문서를 성공적으로 로드했습니다. ---")
    print(SPICY_CONTEXT)
    print("------------------------------------------")
except FileNotFoundError:
    print("경고: 'spicyReceipt.txt' 파일을 찾을 수 없거나 비어있습니다.")
except Exception as e:
    print(f"'spicyReceipt.txt' 로드 중 오류 발생: {e}")


class ReceiptRequest(BaseModel):
    prompt: str  # "소스 배합 비율이 뭐야?"

class ReceiptResponse(BaseModel):
    answer: str  # "마요네즈 30 식초 5 와사비 3 머스타드 5"


@app.post("/api/receipt/big", response_model=ReceiptResponse)
async def get_receipt_answer(request: ReceiptRequest):
    """
    사용자의 'promt'를 받아, 메모리에 로드된 'RECIPE_CONTEXT'를 기반으로
    OpenAI API가 답변을 생성합니다.
    """
    
    if not RECIPE_CONTEXT:
        raise HTTPException(status_code=500, detail="서버에 레시피 문서가 로드되지 않았습니다. 'recipes.txt' 파일을 확인하세요.")

    system_prompt = f"""
    당신은 레시피 전문가입니다.
    오직 아래 [레시피 문서] 내용만을 바탕으로 답변해야 합니다.
    [레시피 문서]에 없는 내용이나 레시피는 "문서에 정보가 없습니다."라고 정확히 답하세요.

    [레시피 문서]:
    {RECIPE_CONTEXT}
    """

    user_question = request.prompt 

    try:
        completion = client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_question}
            ],
            temperature=0  
        )
        
        answer_text = completion.choices[0].message.content
        
        if not answer_text:
             raise HTTPException(status_code=500, detail="OpenAI로부터 유효한 답변을 받지 못했습니다.")

        return ReceiptResponse(answer=answer_text.strip())

    except Exception as e:
        print(f"OpenAI API 호출 중 오류 발생: {e}")
        raise HTTPException(status_code=500, detail=f"API 처리 중 오류 발생: {e}")
    
# --- 변경된 부분 (시작) ---

@app.post("/api/receipt/spicy", response_model=ReceiptResponse)
async def get_receipt_answer(request: ReceiptRequest):
    """
    사용자의 'promt'를 받아, 메모리에 로드된 'RECIPE_CONTEXT'를 기반으로
    OpenAI API가 답변을 생성합니다.
    """
    
    if not RECIPE_CONTEXT:
        raise HTTPException(status_code=500, detail="서버에 레시피 문서가 로드되지 않았습니다. 'recipes.txt' 파일을 확인하세요.")

    system_prompt = f"""
    당신은 레시피 전문가입니다.
    오직 아래 [레시피 문서] 내용만을 바탕으로 답변해야 합니다.
    [레시피 문서]에 없는 내용이나 레시피는 "문서에 정보가 없습니다."라고 정확히 답하세요.

    [레시피 문서]:
    {SPICY_CONTEXT}
    """

    user_question = request.prompt 

    try:
        completion = client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_question}
            ],
            temperature=0  
        )
        
        answer_text = completion.choices[0].message.content
        
        if not answer_text:
             raise HTTPException(status_code=500, detail="OpenAI로부터 유효한 답변을 받지 못했습니다.")

        return ReceiptResponse(answer=answer_text.strip())

    except Exception as e:
        print(f"OpenAI API 호출 중 오류 발생: {e}")
        raise HTTPException(status_code=500, detail=f"API 처리 중 오류 발생: {e}")


#--- 변경된 부분 (끝) ---
# 

@app.post("/api/receipt/pounder", response_model=ReceiptResponse)
async def get_receipt_answer(request: ReceiptRequest):
    """
    사용자의 'promt'를 받아, 메모리에 로드된 'RECIPE_CONTEXT'를 기반으로
    OpenAI API가 답변을 생성합니다.
    """
    
    if not RECIPE_CONTEXT:
        raise HTTPException(status_code=500, detail="서버에 레시피 문서가 로드되지 않았습니다. 'recipes.txt' 파일을 확인하세요.")

    system_prompt = f"""
    당신은 레시피 전문가입니다.
    오직 아래 [레시피 문서] 내용만을 바탕으로 답변해야 합니다.
    [레시피 문서]에 없는 내용이나 레시피는 "문서에 정보가 없습니다."라고 정확히 답하세요.

    [레시피 문서]:
    {POUNDER_CONTEXT}
    """

    user_question = request.prompt 

    try:
        completion = client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_question}
            ],
            temperature=0  
        )
        
        answer_text = completion.choices[0].message.content
        
        if not answer_text:
             raise HTTPException(status_code=500, detail="OpenAI로부터 유효한 답변을 받지 못했습니다.")

        return ReceiptResponse(answer=answer_text.strip())

    except Exception as e:
        print(f"OpenAI API 호출 중 오류 발생: {e}")
        raise HTTPException(status_code=500, detail=f"API 처리 중 오류 발생: {e}")


    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("rag:app", host="0.0.0.0", port=8000, reload=True)