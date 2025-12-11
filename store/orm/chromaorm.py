from __future__ import annotations
from typing import Any, Dict, List, Optional, Type, TypeVar, Union, Tuple
from abc import ABC, abstractmethod
import chromadb
from  chromadb import EmbeddingFunction
import uuid


T = TypeVar("T", bound="BaseVectorModel")

# ==================== Expression ====================

class Expression(ABC):
    @abstractmethod
    def to_chroma_where(self) -> Dict[str, Any]:
        """Convert to Chroma 'where' dict"""
        pass

    def __and__(self, other: "Expression") -> "AndExpression":
        if not isinstance(other, Expression):
            return NotImplemented
        return AndExpression(self, other)

    def __or__(self, other: "Expression") -> "OrExpression":
        if not isinstance(other, Expression):
            return NotImplemented
        return OrExpression(self, other)

    def __invert__(self) -> "NotExpression":
        return NotExpression(self)


class FieldExpression(Expression):
    """字段比较表达式，如 `Chunk.category == "Tag"`"""
    def __init__(self, field_name: str, operator: str, value: Any):
        self.field_name = field_name
        self.operator = operator
        self.value = value

    def to_chroma_where(self) -> Dict[str, Any]:
        if self.operator == "$eq":
            return {self.field_name: self.value}
        elif self.operator == "$ne":
            return {self.field_name: {"$ne": self.value}}
        elif self.operator in ("$gt", "$lt", "$gte", "$lte"):
            return {self.field_name: {self.operator: self.value}}
        elif self.operator == "$in":
            return {self.field_name: {"$in": self.value}}
        elif self.operator == "$nin":
            return {self.field_name: {"$nin": self.value}}
        elif self.operator == "$contains":
            return {self.field_name: {"$contains": self.value}}
        else:
            raise ValueError(f"Unsupported operator: {self.operator}")

    def __repr__(self):
        op_map = {
            "$eq": "==", "$ne": "!=", "$gt": ">", "$lt": "<",
            "$gte": ">=", "$lte": "<=", "$in": "in", "$nin": "not in",
            "$contains": "contains"
        }
        op = op_map.get(self.operator, self.operator)
        return f"{self.field_name} {op} {self.value!r}"


class AndExpression(Expression):
    def __init__(self, *exprs: Expression):
        self.exprs = exprs

    def to_chroma_where(self) -> Dict[str, Any]:
        if len(self.exprs) == 1:
            return self.exprs[0].to_chroma_where()
        return {"$and": [e.to_chroma_where() for e in self.exprs]}

    def __repr__(self):
        return f"({' AND '.join(map(repr, self.exprs))})"


class OrExpression(Expression):
    def __init__(self, *exprs: Expression):
        self.exprs = exprs

    def to_chroma_where(self) -> Dict[str, Any]:
        if len(self.exprs) == 1:
            return self.exprs[0].to_chroma_where()
        return {"$or": [e.to_chroma_where() for e in self.exprs]}

    def __repr__(self):
        return f"({' OR '.join(map(repr, self.exprs))})"


class NotExpression(Expression):
    def __init__(self, expr: Expression):
        self.expr = expr

    def to_chroma_where(self) -> Dict[str, Any]:
        inner = self.expr.to_chroma_where()
        # Chroma 不支持顶层 $not，需转为否定条件
        # 例如：NOT (a == 1) → a != 1
        # 但通用做法：用 $not 包裹（Chroma ≥0.4.22 支持）
        return {"$not": inner}

    def __repr__(self):
        return f"NOT ({self.expr})"


class FieldRef:
    """Represent a field reference on the class, e.g., Chunk.category"""
    def __init__(self, field_name: str):
        self.field_name = field_name

    def __eq__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$eq", value)

    def __ne__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$ne", value)

    def __gt__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$gt", value)

    def __lt__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$lt", value)

    def __ge__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$gte", value)

    def __le__(self, value) -> FieldExpression:
        return FieldExpression(self.field_name, "$lte", value)

    def in_(self, values: List[Any]) -> FieldExpression:
        return FieldExpression(self.field_name, "$in", list(values))

    def not_in(self, values: List[Any]) -> FieldExpression:
        return FieldExpression(self.field_name, "$nin", list(values))

    def contains(self, substring: str) -> FieldExpression:
        return FieldExpression(self.field_name, "$contains", substring)


def preprocess_expressions(*expressions: Expression) -> Optional[Dict[str, Any]]:
    """
    Convert expressions to Chroma 'where' dict.
    Examples:
        Chunk.category == "Tag"          → {"category": "Tag"}
        (Chunk.a > 5) & (Chunk.b < 10)  → {"$and": [{"a": {"$gt": 5}}, {"b": {"$lt": 10}}]}
    """
    if not expressions:
        return None

    # 合并多个表达式为 And
    if len(expressions) == 1:
        where = expressions[0].to_chroma_where()
    else:
        where = AndExpression(*expressions).to_chroma_where()

    return where


# ==================== DatabaseEngine ====================

class ChromaDatabase:
    def __init__(
        self,
        path: Optional[str] = None,

    ):
        self.path = path
        self._client: Optional[chromadb.Client] = None
        self._connected = False

        self.connect()

    def connect(self) -> None:
        """Establish connection to SeekDB server or local file."""
        if self._connected:
            return

        try:

            self._client = chromadb.PersistentClient(
                path = self.path
            )

            self._connected = True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to SeekDB: {e}") from e

    def close(self) -> None:
        self._client = None
        self._connected = False

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _ensure_connected(self):
        if not self._connected:
            self.connect()

    def get_collection(self, 
                       name: str, 
                       embedding_function: Optional[EmbeddingFunction] = None,
                    ) -> chromadb.Collection:
        return self._client.get_or_create_collection(name=name, embedding_function=embedding_function)



    # def create_models(self, models: List[Type[BaseVectorModel]]) -> None:
    #     self._ensure_connected()
    #     for model in models:
    #         collection = self._collection

            

# ==================== Field ====================
class Field:
    """字段描述器"""
    def __init__(self, *, primary_key=False, default=None):
        self.primary_key = primary_key
        self.default = default
        self.name: Optional[str] = None  

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, instance, owner):
        """
        Descriptor 协议：
          - instance is None → 类访问：Chunk.category → 返回 FieldRef
          - instance is not None → 实例访问：chunk.category → 返回值
        """
        if instance is None:
            return FieldRef(self.name)
        else:
            # 实例访问：返回字段值
            return getattr(instance, f"_field_{self.name}", self.default)

    def __set__(self, instance, value):
        setattr(instance, f"_field_{self.name}", value)


# # ==================== 元类：把 Meta.database 挂到类上 ====================
class ModelMeta(type):
    def __new__(mcs, name, bases, ns):
        if name in ("BaseVectorModel", ):
            return super().__new__(mcs, name, bases, ns)


        # 1. 收集 Field
        fields = {}
        for k, v in list(ns.items()):
            if isinstance(v, Field):
                v.name = k
                fields[k] = v
                # ns.pop(k, None)  # remove from class dict to avoid shadowing



        # 2. 合并所有父类的 Meta 信息
        merged_meta_attrs = {}
        for base in reversed(bases):  # 反向遍历，子类优先
            if hasattr(base, '_meta'):
                for key, value in base._meta.__dict__.items():
                    if not key.startswith('_'):
                        merged_meta_attrs[key] = value

        # 3. 获取并合并当前类的 Meta
        if 'Meta' in ns:
            current_meta = ns.pop('Meta')
            current_meta_dict = {
                k: v for k, v in current_meta.__dict__.items() 
                if not k.startswith('_')
            }
            merged_meta_attrs.update(current_meta_dict)

        # 4. 创建合并后的 Meta 对象
        meta = ns.get('Meta', type('Meta', (), {})())
        for k, v in merged_meta_attrs.items():
            setattr(meta, k, v)
        ns["_meta"] = meta    


        # 3. 收集标签, 对于，如果为空，取类名
        # ns["_meta"] = meta
        ns["_label"] = name if not hasattr(ns["_meta"], "collection_name") else ns["_meta"].collection_name
        

        # 4. 收集嵌入模型方法
        emb_func = getattr(meta, "embedding_function", None)
        if emb_func:
            model = getattr(emb_func, "model", "custom")
            provider = getattr(emb_func, "provider", "custom")
            embedding_method_str = f"{model}@{provider}"
        else:
            embedding_method_str = "undefined"

        ns["_embedding_method"] = embedding_method_str


        embedding_field = Field(default=embedding_method_str)
        embedding_field.name = "embedding_method"
        fields["embedding_method"] = embedding_field
        ns["_fields"] = fields


        cls = super().__new__(mcs, name, bases, ns)
        return cls


# # ==================== BaseModel ====================
class BaseVectorModel(metaclass=ModelMeta):
    _fields: Dict[str, Field]
    _label: str
    _meta: Any
    _embedding_method: str

    def __init__(self, **kwargs):
        for field_name in self._fields:
            value = kwargs.get(field_name, self._fields[field_name].default)
            setattr(self, field_name, value) 

    # ---------- 工具 ----------
    @classmethod
    def collection(cls) -> chromadb.Collection:
        return cls._meta.database.get_collection(
            name=cls._label, 
            embedding_function=cls._meta.embedding_function
        )

   # ---------- 增 ----------
    @classmethod
    def _process_metadata(
        cls, 
        metadata: Optional[Dict[str, Any]] = None, 
        **kwargs
    ) -> Tuple[str, Dict[str, Any]]:
        """
        处理 metadata + kwargs → 返回 (chroma_id, processed_metadata)
        """
        # 合并 metadata + kwargs（kwargs 优先）
        input_data = {}
        if metadata:
            input_data.update(metadata)
        input_data.update(kwargs)

        # 找主键字段
        pk_field = next((f for f in cls._fields.values() if f.primary_key), None)
        chroma_id: str

        if pk_field:
            # 1. 从 input_data 取 PK 值
            pk_value = input_data.get(pk_field.name)
            if pk_value is not None:
                chroma_id = str(pk_value)
            else:
                # 2. 未提供 → 自动生成
                chroma_id = str(uuid.uuid4())
                input_data[pk_field.name] = chroma_id
        else:
            # 无 PK → 用 UUID
            chroma_id = str(uuid.uuid4())

        # 构建 processed_metadata：只保留 _fields 中的字段 + embedding_method
        processed_metadata = {}
        for field_name, field in cls._fields.items():
            if field_name == "embedding_method":
                # 自动注入类属性值
                processed_metadata[field_name] = cls._embedding_method
            else:
                # 从 input_data 取，没有则用 default
                value = input_data.get(field_name, field.default)
                processed_metadata[field_name] = value

        return chroma_id, processed_metadata


    @classmethod
    def add(
        cls: Type[T],
        document: str,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> T:
        """添加新记录（重复 ID 会报错）"""
        chroma_id, processed_metadata = cls._process_metadata(metadata, **kwargs)

        collection = cls.collection()
        collection.add(
            ids=[chroma_id],
            documents=[document],
            metadatas=[processed_metadata],
        )

        # 创建实例
        instance = cls(**processed_metadata)
        instance.id = chroma_id
        instance.document = document
        return instance


    @classmethod
    def bulk_add(
        cls: Type[T],
        documents: Union[List[str], str],
        metadatas: Union[List[Dict[str, Any]], Dict[str, Any]] = None,  
        batch_size: int = 100,      
    ):
        if isinstance(documents, str):
            documents = [documents]

        if metadatas is None:
            metadatas = [{} for _ in documents]
        elif isinstance(metadatas, dict):
            metadatas = [metadatas for _ in documents]
        elif len(metadatas) != len(documents):
            raise ValueError("documents 和 metadatas 长度不一致")
        
        ids, processed_matadatas = zip(*[cls._process_metadata(metadata) for metadata in metadatas])
        ids = list(ids)
        processed_matadatas = list(processed_matadatas)

        collection = cls.collection()

        for i in range(0, len(documents), batch_size):
            collection.add(
                ids=ids[i: i + batch_size],
                documents=documents[i : i + batch_size],
                metadatas=processed_matadatas[i : i + batch_size],
            )

        instances = []
        for chroma_id, document, metadata in zip(ids, documents, metadatas):
            instance = cls(**metadata)
            instance.id = chroma_id
            instance.document = document
            instances.append(instance)
        return instances


    @classmethod
    def upsert(
        cls: Type[T],
        document: str,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> T:
        """插入或更新（推荐生产使用）"""
        chroma_id, processed_metadata = cls._process_metadata(metadata, **kwargs)

        collection = cls.collection()
        collection.upsert(
            ids=[chroma_id],
            documents=[document],
            metadatas=[processed_metadata],
        )

        instance = cls(**processed_metadata)
        instance.id = chroma_id
        instance.document = document
        return instance


    @classmethod
    def update(
        cls: Type[T],
        document: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Optional[T]:
        """
        增量更新（保留未提供的字段）
        要求：必须提供主键（通过 metadata 或 kwargs）
        """
        # 1. 提取 PK
        pk_field = next((f for f in cls._fields.values() if f.primary_key), None)
        if not pk_field:
            raise ValueError("update() requires a primary key field")

        input_data = {}
        if metadata:
            input_data.update(metadata)
        input_data.update(kwargs)

        pk_value = input_data.get(pk_field.name)
        if not pk_value:
            raise ValueError(f"Primary key '{pk_field.name}' is required for update()")

        chroma_id = str(pk_value)

        # 2. 获取现有记录
        collection = cls.collection()
        existing = collection.get(ids=[chroma_id], include=["metadatas", "documents"])
        if not existing["ids"]:
            return None  # 不存在

        # 3. 合并更新
        old_metadata = existing["metadatas"][0] or {}
        old_document = existing["documents"][0] if existing["documents"] else ""

        # 新 document（优先用传入的）
        new_document = document if document is not None else old_document

        # 新 metadata：old + new（新值覆盖旧值）
        new_metadata = old_metadata.copy()
        new_metadata.update(input_data)

        # 重新处理（注入 embedding_method 等）
        _, processed_metadata = cls._process_metadata(new_metadata)

        # 4. 执行更新
        collection.update(
            ids=[chroma_id],
            documents=[new_document],
            metadatas=[processed_metadata],
        )

        # 5. 返回实例
        instance = cls(**processed_metadata)
        instance.id = chroma_id
        instance.document = new_document
        return instance

    # ---------- 查 ----------
    @classmethod
    def find(
        cls: Type[T],
        *expressions: Expression,
        ids: Optional[Union[str, List[str]]] = None,
        ) -> List[T]:
        """
        根据条件查询记录
        
        Args:
            *expressions: 查询条件，如 Chunk.category == "Tag"
            ids: 指定 ID 列表（与 where 条件 AND 关系）
        
        Returns:
            匹配的模型实例列表
        """

        # 1. 构建 where 条件
        where = preprocess_expressions(*expressions) if expressions else None
        
        # 2. 规范化 ids
        if ids is not None:
            if isinstance(ids, str):
                ids = [ids]
        
        # where 和 ids 不能同时为 None
        if where is None and ids is None:
            return []
            
        # 3. 获取 collection
        collection = cls.collection()

        # 4. 调用 Chroma get()
        results = collection.get(
            ids=ids,          
            where=where,  
            include=["documents", "metadatas", "embeddings"],    
        )
        ids = results["ids"]
        documents = results["documents"]
        metadatas = results["metadatas"]

        
        instances = []
        for chroma_id, document, metadata in zip(ids, documents, metadatas):
            instance = cls(**metadata)
            instance.id = chroma_id      
            instance.document = document 
            instances.append(instance )
        
        return ListVectorModel(instances)
    


    # ---------- 删 ----------
    @classmethod
    def delete(
        cls: Type[T],
        *expressions: Expression,
        ids: Optional[Union[str, List[str]]] = None,
        ) -> int:
        """
        根据 条件 删除记录
        
        Args:
            ids: 删除的 ID 列表
        """
        # 1. 构建 where 条件
        where = preprocess_expressions(*expressions) if expressions else None
        
        # 2. 规范化 ids
        if ids is not None:
            if isinstance(ids, str):
                ids = [ids]

        ##  where 和 ids 不能同时为 None
        if where is None and ids is None:
            return 0

            
        # 3. 获取 collection
        collection = cls.collection()
        
        # 4. 先查询将要删除的记录数量
        records_to_delete = collection.get(ids=ids, where=where)
        count_before_delete = len(records_to_delete["ids"])
        
        # 5. 执行删除
        collection.delete(
            ids=ids,
            where=where,
        )
        
        return count_before_delete





    # ---------- 工具 ----------
    def dicts(self):
        """返回所有字段 + id/document"""
        d = {}
        
        # 1. 业务字段（通过 Field.__get__ 读）
        for name in self._fields:
            d[name] = getattr(self, name)
        
        # 2. 额外属性
        if hasattr(self, 'id'):
            d['id'] = self.id
        if hasattr(self, 'document'):
            d['document'] = self.document
        if hasattr(self, 'score'):
            d['score'] = self.score
        
        return d   



    # ---------- 检索 ----------
    @classmethod
    def retrieve(
        cls: Type[T],
        *expressions: Expression,
        query_texts: Union[str, List[str]],
        top_k: int = 3,
        ) -> List[T]:
        """
        """
        query_texts = [query_texts] if isinstance(query_texts, str) else query_texts
        n_querys = len(query_texts)

        # 构建 where 条件
        where = preprocess_expressions(*expressions) if expressions else None
        
        # 进行检索
        collection = cls.collection()
        results = collection.query(
            query_texts=query_texts,
            n_results=top_k,
            where=where,
        )

        ## 处理结果
        all_instances = []
        for i in range(n_querys):
            ids = results["ids"][i]
            documents = results["documents"][i]
            metadatas = results["metadatas"][i]
            scores = results["distances"][i]

            
            instances = []
            for chroma_id, document, score, metadata in zip(ids, documents, scores, metadatas):
                instance = cls(**metadata)
                instance.id = chroma_id      
                instance.document = document 
                instance.score = score
                instances.append(instance )
            
            all_instances.append(ListVectorModel(instances))
        
        if n_querys <= 1:
            return all_instances[0]
        return ListVectorModel(all_instances)


class ListVectorModel(List[T]):

    def dicts(self):
        return [item.dicts() for item in self] 
    
    def documents(self):
        return [item.document for item in self]
    
    def ids(self):
        return [item.id for item in self]