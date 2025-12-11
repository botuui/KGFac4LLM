from pydantic import BaseModel
from typing import Literal, AnyStr


class TagEntity(BaseModel):
    tag_id: AnyStr
    name: AnyStr
    desc: AnyStr
    category: Literal["功能", "场景"]


class CaseEntity(BaseModel):
    case_id: AnyStr
    name: AnyStr
    desc: AnyStr
    code: AnyStr
    doc_id: AnyStr
    category: Literal["文档案例", "项目案例"]


class ComponentEntity(BaseModel):
    component_id: AnyStr
    name: AnyStr
    desc: AnyStr
    propertys: AnyStr
    ver: AnyStr
    doc_id: AnyStr
    category: Literal["FAC组件", "FUC组件", "FACT组件"]



class ChunkSchema(BaseModel):
    chunk_id: AnyStr
    doc_id: AnyStr
    project_id: AnyStr
    category: Literal["文档案例", "项目案例", "FAC组件", "FUC组件", "FACT组件", "场景标签", "功能标签"]
    deleted: int = 0