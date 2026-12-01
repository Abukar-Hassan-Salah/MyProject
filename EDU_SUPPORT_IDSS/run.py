"""Start local app: python run.py"""
import uvicorn
if __name__ == '__main__':
    print('EDU-SUPPORT IDSS demo → http://127.0.0.1:8000')
    uvicorn.run('app:app', host='127.0.0.1', port=8000, reload=False)
