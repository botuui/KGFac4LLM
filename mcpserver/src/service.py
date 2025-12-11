from fastapi import APIRouter, Query
from kbretriever.retriever import Retriever
from .response import response_400, response_200
from typing import Literal

retrieveServer = APIRouter()

    
@retrieveServer.get("/getDashComponentsList", description="通过组件包的名称，获取组件列表")
async def get_components_list(
    package:Literal["all", "fac", "fuc", "fact"] = Query("all", description="组件包的名称"), 
):
    ''' 获取组件列表

    Args:
        package (Literal["all", "fac", "fuc", "fact"], optional): 组件包的名称. Default to 'all'
    '''
    try:
        component = Retriever().get_components_list(package=package, return_mode="text")
        return response_200(data=component)

    except Exception as e:
        return response_400(message=f"内部服务异常:{e}")


@retrieveServer.get("/getComponentDetailByName", description="通过组件名称，获取组件详情以及基础用例")
async def get_component_detail_by_name(
    name:str = Query(..., description="组件名称"), 
    return_case:bool = Query(False, description="是否返回基础用例信息"), 
):
    try:
        component = Retriever().get_component_detail_by_name(name=name, return_case=return_case, return_mode="text")
        return response_200(data=component)

    except Exception as e:
        return response_400(message=f"内部服务异常:{e}")    



@retrieveServer.get("/deepLevelRetrieve", description="自适应深度检索,根据用户的提问自动检索最相关的案例和组件")
async def deep_level_retrieve(
    query:str = Query(..., description="检索的文本"), 
    top_k_cases:int = Query(20, description="通过语义检索的案例数量"), 
    top_k_tags:int = Query(10, description="通过语义检索的标签数量"), 
    use_reranker:bool = Query(True, description="是否使用reranker模型对初筛结果进行排序"), 
    return_components: bool = Query(False, description="是否返回组件信息（建议不返回，容易超模型上下文长度限制）"), 
):
    ''' 深度检索功能,通过语义及知识图谱检索，根据用户输入的文本，检索最相关的案例及组件信息

    Args:
        query (str): 检索的文本
        top_k_cases (int, optional): 语义检索案例数量. Defaults to 20.
        top_k_tags (int, optional): 语义检索标签数量. Defaults to 10.
        use_reranker (bool, optional): 是否使用reranker对初筛结果进行排序. Defaults to False.
        return_components (bool, optional): 是否返回组件信息. Defaults to True.
    '''
    try:
        results = Retriever().retrieve_deeplevel(
            query=query, 
            top_k_cases=top_k_cases, 
            top_k_tags=top_k_tags, 
            use_reranker=use_reranker, 
            return_components=return_components, 
            return_mode="text"
        )
        return response_200(data=results)
    
    except Exception as e:
        return response_400(message=f"内部服务异常:{e}")