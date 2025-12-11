import os
import sys

sys.path.append( os.getcwd() )


from kbretriever.retriever import Retriever

retriever = Retriever()
### ==================================  基础语义搜索  ==================================

res = retriever.basic_semantic_retrieve(
    query = "设计一个用户登录页面",
    top_k = 2,
    target = "tag"
)
print("==================================  基础语义搜索  ==================================")
print(res)

### ==================================  自适应深度检索  ==================================
res = retriever.retrieve_deeplevel(
    query = "设计一个用户登录页面",
    top_k_cases = 2,
    top_k_tags = 5,
    use_reranker = True,
    return_components=False,
    return_mode="text"
)
print("==================================  自适应深度检索  ==================================")
print(res)


