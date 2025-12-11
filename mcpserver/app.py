import os
import sys

sys.path.append( os.getcwd() )

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi_mcp import FastApiMCP
import uvicorn
from src.service import retrieveServer


# app_description = """本服务将FAC、FUC、FACT三个组件库文档制作成了AI知识库，基于知识图谱和嵌入向量技术，通过RAG技术作为LLM外挂知识，来增强LLM写dash代码的能力。
# 其中，feffery-antd-components（简称fac），基于著名的React UI组件库ant design进行大量二次开发，将ant design中的诸多实用组件及特性引入Dash，帮助开发者纯Python构建现代化高质量且任意复杂程度的交互式web应用，帮助你将有关web应用的美好憧憬✨高效地实现。
# feffery-utils-components（简称fuc），基于react生态，将众多碎片化的实用功能移植封装为简单易用的Dash组件，从而辅助构建更强大的应用。
# feffery-antd-charts（简称fact），基于Ant Design Charts将常用数据可视化图表封装为方便易用的Dash组件，充分简化应用构建中的图表可视化功能开发过程。
# """

app_description = ""


app = FastAPI(
    title='FAC、FUC、FACT组件知识库MCP服务',
    description=app_description,
    version='0.0.1',
)
# app.openapi = custom_openapi

app.include_router(retrieveServer, prefix="", tags=['知识检索'])


mcp = FastApiMCP(
    app,
    name="FAC、FUC、FACT组件知识库MCP服务",
    description=app_description,
    describe_full_response_schema=True,  # Describe the full response JSON-schema instead of just a response example
    describe_all_responses=False,  # Describe all the possible responses instead of just the success (2XX) response
)

mcp.mount_http()


if __name__ == '__main__':
    uvicorn.run(
        app='app:app',
        host='127.0.0.1',
        port=8060,
        reload=True
    )