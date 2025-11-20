import base64
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from openai import OpenAI
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from typing import List
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
client = OpenAI()

BASE_DIR = Path(__file__).resolve().parent
CORRECT_HAMBURGER_COMBO = [1, 2, 4, 5]

PRETTY_PATHS = [BASE_DIR / f"{i}.png" for i in range(1, 5)]
UGLY_PATHS   = [BASE_DIR / f"{i}.png" for i in range(5, 9)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("참조 이미지 준비 완료")
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/", response_class=HTMLResponse)
async def get_client():
    index_path = BASE_DIR / "index.html"
    try:
        with index_path.open("r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse("<h1>index.html 파일이 없습니다.</h1>")

@app.websocket("/api/hamburger")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            examples_list = data.get("examples")
            
            if examples_list is None:
                await websocket.send_json({"type": "error", "message": "'examples' 키가 필요합니다."})
                continue
            
            if examples_list == CORRECT_HAMBURGER_COMBO:
                image_paths = PRETTY_PATHS
                prompt_text = "보기 좋고 고품질의 햄버거를 다음 참조 이미지 스타일로 그리세요."
            else:
                image_paths = UGLY_PATHS
                prompt_text = "못생기고 색이 이상하거나 재료가 이상한 햄버거를 그리세요. 스타일은 다음을 참고하세요. in the style of these reference images."

            image_files = [open(p, "rb") for p in image_paths]

            try:
                result = client.images.edit(
                    model="gpt-image-1",
                    image=image_files,
                    prompt=prompt_text
                )

                image_base64 = result.data[0].b64_json
                image_bytes = base64.b64decode(image_base64)

                await websocket.send_json({
                    "type": "full_image",
                    "b64_data": image_base64
                })

                with open(BASE_DIR / "hamburger_generated.png", "wb") as f:
                    f.write(image_bytes)

            except Exception as e:
                await websocket.send_json({"type": "error", "message": f"OpenAI API 오류: {str(e)}"})

            finally:
                for f in image_files:
                    f.close()

    except WebSocketDisconnect:
        print("클라이언트 연결 종료")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("hamburger:app", host="127.0.0.1", port=8000, reload=True)
