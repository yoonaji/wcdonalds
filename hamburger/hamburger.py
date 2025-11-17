import os
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List
import asyncio

from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

try:
    client = AsyncOpenAI()
except Exception as e:
    print("="*50)
    print("OPENAI_API_KEY 환경 변수가 설정되지 않았습니다.")
    print("터미널에서 'export OPENAI_API_KEY=sk-...' 명령어를 실행하세요.")
    print("="*50)
    client = None

# 정답 햄버거 조합이라 수정해야할듯 합니다
CORRECT_HAMBURGER_COMBO = [1, 2, 4, 5]

@app.get("/", response_class=HTMLResponse)
async def get_client():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>index.html 파일을 찾을 수 없습니다.</h1>")

@app.websocket("/api/hamburger")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket 연결을 처리하고, 클라이언트로부터 'examples' 리스트를 받아
    OpenAI로부터 이미지 스트림을 받아 실시간으로 클라이언트에 재전송합니다.
    """
    await websocket.accept()
    print("클라이언트가 연결되었습니다.")
    
    if not client:
        await websocket.send_json({"type": "error", "message": "서버의 OpenAI API 키가 설정되지 않았습니다."})
        await websocket.close()
        return

    try:
        while True:
            data = await websocket.receive_json()
            examples_list = data.get("examples")
            
            if examples_list is None:
                await websocket.send_json({"type": "error", "message": "'examples' 키가 필요합니다."})
                continue
                
            print(f"요청 수신: {examples_list}")

            # 햄버거 프롬프트 수정하기
            if examples_list == CORRECT_HAMBURGER_COMBO:
                prompt_text = "A beautiful, delicious gourmet hamburger on a clean white background, studio lighting, high resolution photography."
            else:
                prompt_text = "A strange and weird hamburger with large demonic horns growing out of the bun, cartoon style, on a plain background."

            try:
                stream = await client.responses.create(
                    model="gpt-4o", 
                    input=prompt_text,
                    stream=True,
                    # 이미지를 3단계로 나눠서 받음
                    tools=[{"type": "image_generation", "partial_images": 3}], 
                )
                
                print(f"OpenAI로 스트림 요청 전송: {prompt_text}")

                # 4. OpenAI 스트림을 받아 클라이언트로 즉시 재전송
                async for event in stream:
                    if event.type == "response.image_generation_call.partial_image":
                        print(f"부분 이미지 수신 (인덱스: {event.partial_image_index})")
                        await websocket.send_json({
                            "type": "partial_image",
                            "index": event.partial_image_index,
                            "b64_data": event.partial_image_b64
                        })
                    
                    elif event.type == "response.image_generation_call.full_image":
                         # 최종 이미지도 전송 (선택 사항이지만, 완료 신호로 좋음)
                         print("최종 이미지 수신")
                         await websocket.send_json({
                            "type": "full_image",
                            "b64_data": event.full_image_b64
                         })

                await websocket.send_json({"type": "stream_done"})
                print("클라이언트로 스트림 완료 전송.")

            except Exception as e:
                print(f"OpenAI API 오류: {e}")
                await websocket.send_json({"type": "error", "message": f"OpenAI API 오류: {str(e)}"})

    except WebSocketDisconnect:
        print("클라이언트 연결이 끊어졌습니다.")
    except Exception as e:
        print(f"알 수 없는 오류 발생: {e}")
        await websocket.close(code=1011)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)        