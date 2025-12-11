from __future__ import annotations
import os, datetime as dt
from typing import Any, Dict, List, Optional, Type, TypeVar, Union, Literal, Tuple
from neo4j import GraphDatabase, Driver
from neo4j.exceptions import ClientError


from enum import Enum, auto


class Operator(Enum):
    EQ = "="
    NE = "<>"
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="
    IN = "IN"
    CONTAINS = "CONTAINS"
    STARTS_WITH = "STARTS_WITH"
    ENDS_WITH = "ENDS_WITH"

class LogicalOperator(Enum):
    AND = auto()
    OR = auto()
    NOT = auto()


class DeferredField:
    __slots__ = ("owner_model", "field_name")

    def __init__(self, owner_model: Type[Union[BaseNodeModel, BaseEdgeModel]], field_name: str):
        self.owner_model = owner_model  
        self.field_name = field_name

    def __eq__(self, other): return Expression(self.owner_model, self.field_name, Operator.EQ, other)
    def __ne__(self, other): return Expression(self.owner_model, self.field_name, Operator.NE, other)
    def __gt__(self, other): return Expression(self.owner_model, self.field_name, Operator.GT, other)
    def __ge__(self, other): return Expression(self.owner_model, self.field_name, Operator.GE, other)
    def __lt__(self, other): return Expression(self.owner_model, self.field_name, Operator.LT, other)
    def __le__(self, other): return Expression(self.owner_model, self.field_name, Operator.LE, other)
    def contains(self, other): return Expression(self.owner_model, self.field_name, Operator.CONTAINS, other)
    def starts_with(self, other): return Expression(self.owner_model, self.field_name, Operator.STARTS_WITH, other)
    def ends_with(self, other): return Expression(self.owner_model, self.field_name, Operator.ENDS_WITH, other)
    def in_(self, values): return Expression(self.owner_model, self.field_name, Operator.IN, values)


class Expression:
    __slots__ = ("owner_model", "field_name", "operator", "value")

    def __init__(self, owner_model: Type[Union[BaseNodeModel, BaseEdgeModel]], 
                 field_name: str, operator: Operator, value):
        self.owner_model = owner_model
        self.field_name = field_name
        self.operator = operator
        self.value = value

    def __eq__(self, other): return Expression(self.owner_model, self.field_name, Operator.EQ, other)
    def __ne__(self, other): return Expression(self.owner_model, self.field_name, Operator.NE, other)
    def __gt__(self, other): return Expression(self.owner_model, self.field_name, Operator.GT, other)
    def __ge__(self, other): return Expression(self.owner_model, self.field_name, Operator.GE, other)
    def __lt__(self, other): return Expression(self.owner_model, self.field_name, Operator.LT, other)
    def __le__(self, other): return Expression(self.owner_model, self.field_name, Operator.LE, other)

    def contains(self, other):       return Expression(self.owner_model, self.field_name, Operator.CONTAINS, other)
    def starts_with(self, other):    return Expression(self.owner_model, self.field_name, Operator.STARTS_WITH, other)
    def ends_with(self, other):      return Expression(self.owner_model, self.field_name, Operator.ENDS_WITH, other)
    def in_(self, values):           return Expression(self.owner_model, self.field_name, Operator.IN, values)

    # --- 逻辑操作符 ---
    def __and__(self, other):
        return CombinedExpression(self, LogicalOperator.AND, other)

    def __or__(self, other):
        return CombinedExpression(self, LogicalOperator.OR, other)

    def __invert__(self):
        return CombinedExpression(self, LogicalOperator.NOT)

    # 对称支持（确保右操作数是 Expression/Combined 时也能组合）
    __rand__ = __and__
    __ror__ = __or__

class CombinedExpression:
    """表示逻辑组合表达式：AND / OR / NOT"""
    def __init__(self, left, operator: LogicalOperator, right=None):
        self.left = left      
        self.operator = operator
        self.right = right   

    def __and__(self, other):
        return CombinedExpression(self, LogicalOperator.AND, other)

    def __or__(self, other):
        return CombinedExpression(self, LogicalOperator.OR, other)

    def __invert__(self):
        return CombinedExpression(self, LogicalOperator.NOT)

    # 允许 Expression & CombinedExpression 混合运算（对称）
    __rand__ = __and__
    __ror__ = __or__



def preprocess_expressions(*args, alas="n"):
    params = {}
    conditions = []
    param_counter = 0

    def _walk(expr) -> str:
        """递归解析表达式，返回条件字符串（如 'n.name = $p1'），并副作用填充 params"""
        nonlocal param_counter

        if isinstance(expr, Expression):
            param_counter += 1
            param_name = f"{alas}_p{param_counter}"
            field_ref = f"{alas}.{expr.field_name}"

            if expr.operator == Operator.CONTAINS:
                cond = f"{field_ref} CONTAINS ${param_name}"
            elif expr.operator == Operator.STARTS_WITH:
                cond = f"{field_ref} STARTS WITH ${param_name}"
            elif expr.operator == Operator.ENDS_WITH:
                cond = f"{field_ref} ENDS WITH ${param_name}"
            elif expr.operator == Operator.IN:
                cond = f"{field_ref} IN ${param_name}"
                params[param_name] = list(expr.value)
            else:  # EQ, NE, GT, GE, LT, LE
                op = expr.operator.value
                cond = f"{field_ref} {op} ${param_name}"

            params[param_name] = expr.value
            return cond

        elif isinstance(expr, CombinedExpression):
            if expr.operator == LogicalOperator.NOT:
                sub_cond = _walk(expr.left)
                # NOT 必须括号（Cypher 要求）
                return f"(NOT {sub_cond})"
            else:
                left_cond = _walk(expr.left)
                right_cond = _walk(expr.right)
                op = "AND" if expr.operator == LogicalOperator.AND else "OR"
                # 子表达式必须括号包裹！防止 a OR b AND c 被误解析
                return f"({left_cond} {op} {right_cond})"

        else:
            raise TypeError(f"Unsupported expression type: {type(expr)}")

    for arg in args:
        if arg is not None:
            cond_str = _walk(arg)
            conditions.append(cond_str)

    return params, conditions



T = TypeVar("T", bound="BaseNodeModel")
R = TypeVar("R", bound="BaseEdgeModel")


class Neo4jEngine:
    def __init__(self, uri=None, user=None, password=None, verbose=False, **settings):
        self.uri = uri or settings.NEO4J_URI
        self.user = user or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        self.verbose = verbose
        self._driver = None
        self.connect()

    def connect(self):
        """Establish database connection"""
        try:
            self._driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        except Exception as e:
            raise Exception(f"Neo4j connection failed: {e}")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        if self._driver:
            self._driver.close()

    @property
    def driver(self) -> Driver:
        return self._driver

    def verbose_print(self, query, params=None):
        if self.verbose:
            debug_info = f"[QUERY] {query} {params or ''}"
            print(debug_info)

    # 生命周期钩子，也可以放 create_tables / drop_tables 等
    def create_models(self, models: List[Type[BaseNodeModel]]):
        for model in models:
            model._ensure_schema()


class ListResult(List[T]):
    """让查询结果支持链式 .dict()"""
    def dicts(self) -> List[Dict[str, Any]]:
        return [item.__dict__ for item in self]


# ==================== Field ====================
class Field:
    def __init__(self, *, primary_key=False, index=False, unique=False, default=None):
        self.primary_key = primary_key
        self.index = index
        self.unique = unique
        self.default = default
        self.name = None  # 元类注入

    def to_cypher_value(self, value):
        if isinstance(value, (dt.date, dt.datetime)):
            return value.isoformat()
        return value

    def __get__(self, obj, owner):
        if obj is None:
            return DeferredField(owner, self.name)  
        return obj.__dict__.get(self.name, self.default)



# ==================== 元类：把 Meta.database 挂到类上 ====================
class ModelMeta(type):
    def __new__(mcs, name, bases, ns):
        if name in ("BaseNodeModel", "BaseEdgeModel"):
            return super().__new__(mcs, name, bases, ns)


        # 1. 收集 Field
        fields = {}
        for k, v in list(ns.items()):
            if isinstance(v, Field):
                v.name = k
                # fields[k] = ns.pop(k)
                fields[k] = v
        ns["_fields"] = fields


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

        # 4. 验证必要字段存在
        if 'graph_engine' not in merged_meta_attrs:
            raise ValueError(f"{name} 必须声明 class Meta: graph_engine = ...")



        # 3. 收集标签, 对于，如果为空，取类名
        ns["_label"] = name if not hasattr(ns["_meta"], "category_name") else ns["_meta"].category_name
 

        cls = super().__new__(mcs, name, bases, ns)
        return cls


# ==================== BaseModel ====================
class BaseNodeModel(metaclass=ModelMeta):
    _fields: Dict[str, Field]
    _label: str
    _meta: Any

    def __init__(self, **kwargs):
        for f in self._fields.values():
            setattr(self, f.name, kwargs.get(f.name, f.default))

    # ---------- 工具 ----------
    @classmethod
    def driver(cls) -> Driver:
        return cls._meta.graph_engine.driver


    # ----------  Schema  ----------
    @classmethod
    def _ensure_schema(cls):
        for f in cls._fields.values():
            if f.primary_key or f.unique:
                cypher = (
                    f"CREATE CONSTRAINT {cls._label}_{f.name}_unique "
                    f"IF NOT EXISTS FOR (n:{cls._label}) REQUIRE n.{f.name} IS UNIQUE")
                with cls.driver().session() as s:
                    s.run(cypher)

            elif f.index:
                cypher = (
                    f"CREATE INDEX {cls._label}_{f.name}_index "
                    f"IF NOT EXISTS FOR (n:{cls._label}) ON (n.{f.name})")
                with cls.driver().session() as s:
                    s.run(cypher)
    # ---------- 增 ----------
    @classmethod
    def create(cls, props: Optional[dict] = None, **kwargs):

        # 合并传入的属性
        properties = props or {}
        properties.update(kwargs)
        
        # 获取主键字段信息
        pk_field = next((f for f in cls._fields.values() if f.primary_key), None)
        pk_name = pk_field.name if pk_field else "id"

        # 获取主键值
        pk_value = properties.get(pk_name)
        if pk_field and pk_value is None:
            raise ValueError(f"必须提供主键字段 '{pk_name}' 的值")


       # 处理所有属性，应用字段转换
        processed_props = {}
        for key, value in properties.items():
            field = cls._fields.get(key)
            if field:
                processed_props[key] = field.to_cypher_value(value)
            else:
                print(f"警告: 字段 '{key}' 未在 {cls._label} 中定义，已忽略")


        # 构建查询
        merge_key = pk_name if pk_field else "id"
        query = (f"MERGE (n:{cls._label} {{{merge_key}: ${merge_key}}}) "
                 f"SET n += $props "
                 f"RETURN n")
        
        params = {merge_key: pk_value, "props": processed_props}

        cls._meta.graph_engine.verbose_print(query, params)
        with cls.driver().session() as s:
            results = s.run(query, params or {})
            result = results.single()["n"]
        
        # 创建并返回实例
        instance = cls(**dict(result))
        return instance  
        

    @classmethod
    def batch_create(cls, props_list: List[dict]):
        ''' 批量创建 实例'''

        # 获取主键字段信息
        pk_field = next((f for f in cls._fields.values() if f.primary_key), None)
        pk_name = pk_field.name if pk_field else "id"


       # 处理所有属性，应用字段转换
        processed_props = []
        undefined_fields = []
        for prop in props_list:
            temp_processed = {}
            for key, value in prop.items():
                field = cls._fields.get(key)
                if field:
                    temp_processed[key] = field.to_cypher_value(value)
                else:
                    undefined_fields.append(key)
            processed_props.append(temp_processed)

        if undefined_fields:
            undefined_fields = '、'.join(f"`{fd}`" for fd in set(undefined_fields))
            print(f"警告: 字段 {undefined_fields} 未在 {cls._label} 中定义，已忽略")


        query = (f"UNWIND $props_list AS props "
                 f"MERGE (n:{cls._label} {{{pk_name}: props.{pk_name}}}) "
                 f"SET n += props "
                 f"RETURN n")

        params = {"props_list": processed_props}

        cls._meta.graph_engine.verbose_print(query, params)
        
        with cls.driver().session() as session:
            result = session.run(query, params)
            records = [cls(**dict(record["n"])) for record in result]
        
        return len(records)

    # ---------- 查 ----------
    @classmethod
    def get(cls: Type[T], *expressions) -> Optional[T]:
        ''' 根据条件查询 某个实例本身'''
        params, conditions = preprocess_expressions(*expressions)
        
        where = " AND ".join(conditions) if conditions else "1=1"
        query = f"MATCH (n:{cls._label}) WHERE {where} RETURN n LIMIT 1"

        cls._meta.graph_engine.verbose_print(query, params)


        with cls.driver().session() as s:
            records = list(s.run(query, params))   
        if not records:
            return None
        return cls(**dict(records[0]["n"]))

    @classmethod
    def find(cls: Type[T], *expressions) -> List[T]:
        ''' 根据条件查询 多个实例本身'''

        params, conditions = preprocess_expressions(*expressions)
        
        where = " AND ".join(conditions) if conditions else "1=1"
        query = f"MATCH (n:{cls._label}) WHERE {where} RETURN n"
        
        cls._meta.graph_engine.verbose_print(query, params)
                
        with cls.driver().session() as s:
            records = list(s.run(query, params))  
        return ListResult(cls(**dict(record["n"])) for record in records)



    # ---------- 删 ----------
    @classmethod
    def delete(cls, *expressions) -> Tuple[int, int]:

        params, conditions = preprocess_expressions(*expressions)

        where = " AND ".join(conditions) if conditions else "1=1"
        query = (f"MATCH (n:{cls._label}) "
                 f"WHERE {where} "
                 f"WITH n, COUNT {{ (n)-[]-() }} AS rel_cnt "
                 f"DETACH DELETE n "
                 f"RETURN count(n) AS deleted_node_count, sum(rel_cnt) AS deleted_rel_count")

        cls._meta.graph_engine.verbose_print(query, params)

        with cls._meta.graph_engine.driver.session() as session:
            result = session.run(query, params)
            record = result.single()          
            deleted = (record["deleted_node_count"], record["deleted_rel_count"] )
        return deleted

    # ---------- 图方法 ----------
    @classmethod
    def find_adjacents(cls, start_node_expr: Optional[CombinedExpression] = None,
                       end_node_expr: Optional[CombinedExpression] = None, 
                       edge_expr: Optional[CombinedExpression] = None, 
                       node_model: Union[List[BaseNodeModel], BaseNodeModel, List[str], str] = None, 
                       edge_model: Union[List[BaseEdgeModel], BaseEdgeModel, List[str], str] = None, 
                       depth: int = 1, 
                       limit: Optional[int] = None, 
                       ) -> List[T]:
        ''' 查询 实体n跳相邻实体
        
        ```cypher
            MATCH (start:Tag)
            MATCH p = (start)-[:Related1|Related2*1..2]->(n)
            WHERE (start.name CONTAINS $p_1)
            AND ALL(r IN relationships(p) WHERE r.weight > $p_2)
            AND (n.status = $p_3)
            RETURN DISTINCT n, length(p) AS hop
            ORDER BY hop ASC
            LIMIT 50

        ```
        '''
        if start_node_expr:
            params_start_node, conditions_start_node = preprocess_expressions(start_node_expr, alas="ns")
            where_start_node = ["(" + " AND ".join(conditions_start_node) + ")", ]
        else:
            params_start_node = {}
            where_start_node = []

        if end_node_expr:
            params_end_node, conditions_end_node = preprocess_expressions(end_node_expr, alas="n")
            where_end_node = ["(" + " AND ".join(conditions_end_node) + ")", ]
        else:
            params_end_node = {}
            where_end_node = []


        if edge_expr:
            params_edge, conditions_edge = preprocess_expressions(edge_expr, alas="r")
            where_edge = ["ALL(r IN relationships(p) WHERE " + " AND ".join(conditions_edge) + " )", ]
        else:
            params_edge = {}
            where_edge = []

        conditions = where_start_node + where_edge + where_end_node

        where = " AND ".join(conditions) if conditions else "1=1"
        params = {**params_start_node, **params_end_node, **params_edge}
        
        rel_type = ""
        if edge_model:
            if not isinstance(edge_model, list):
                edge_model = [edge_model, ]
            
            rels = []
            for rel in edge_model:
                if isinstance(rel, str): 
                    rels.append(rel)
                elif isinstance(rel, type) and issubclass(rel, BaseEdgeModel):
                    rels.append(rel._label)
                else:
                    raise ValueError("rel_model must be a list of str or BaseEdgeModel")
            rel_type = ":" + "|".join(rels)

        node_type = ""
        if node_model:
            if not isinstance(node_model, list):
                node_model = [node_model, ]
            
            nodes = []
            for node in node_model:
                if isinstance(node, str): 
                    nodes.append(node)
                elif isinstance(node, type) and issubclass(node, BaseNodeModel):
                    nodes.append(node._label)
                else:
                    raise ValueError("node_model must be a list of str or BaseNodeModel")
            node_type = ":" + "|".join(nodes)


        query = (f"MATCH (ns:{cls._label}) "
                 f"MATCH p = (ns)-[{rel_type}*1..{depth}]-(n{node_type}) "
                 f"WHERE {where} "
                 f"RETURN DISTINCT n{' LIMIT ' + str(limit) if limit else ''}" )

        cls._meta.graph_engine.verbose_print(query, params)
                
        with cls.driver().session() as s:
            records = list(s.run(query, params))  
        return [dict(record["n"]) for record in records]



    # ---------- 辅助方法 ----------
    def dicts(self):
        return {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
    

    def __repr__(self):
        return f"<{self._label} {dict(self.__dict__)}>"



# ==================== 关系模型 ====================
class BaseEdgeModel(metaclass=ModelMeta):
    """
    把关系当模型用：
    支持 save / delete / find / dicts
    """
    _fields: Dict[str, Field]
    _label: str
    _meta: Any

    def __init__(self, **kwargs):
        for f in self._fields.values():
            setattr(self, f.name, kwargs.get(f.name, f.default))

    @classmethod
    def driver(cls) -> Driver:
        return cls._meta.graph_engine.driver


    # ---------- 查 ----------
    @classmethod
    def get(cls: Type[T], *expressions) -> Optional[T]:
        ''' 根据条件查询 某个关系本身'''
        params, conditions = preprocess_expressions(*expressions)
        
        where = " AND ".join(conditions) if conditions else "1=1"
        query = f"MATCH (a)-[r:{cls._label}]->(b)  WHERE {where} RETURN r LIMIT 1"

        cls._meta.graph_engine.verbose_print(query, params)

        with cls.driver().session() as s:
            records = list(s.run(query, params))   
        if not records:
            return None
        return cls(**dict(records[0]["r"]))

    def find(cls: Type[T], *expressions) -> ListResult:
        ''' 查询 符合关系的属性 所有关系'''
        params, conditions = preprocess_expressions(*expressions)
        
        where = " AND ".join(conditions) if conditions else "1=1"
        query = f"MATCH (a)-[r:{cls._label}]->(b)  WHERE {where} RETURN r"

        cls._meta.graph_engine.verbose_print(query, params)


        with cls.driver().session() as s:
            records = list(s.run(query, params))  
        return ListResult(cls(**dict(record["r"])) for record in records)

    # ---------- 增 ----------
    @classmethod
    def create(cls, start: BaseNodeModel, end: BaseNodeModel, props :Optional[Dict] = None, **kwargs):
        """
        新增关系
        """
        pk_s = next(f for f in start._fields.values() if f.primary_key).name
        pk_e = next(f for f in end._fields.values() if f.primary_key).name

        props =  props or {}
        props.update(kwargs)
        processed_props = {}
        for key, value in props.items():
            field = cls._fields.get(key)
            if field:
                processed_props[key] = field.to_cypher_value(value)
            else:
                # processed_props[key] = value  
                print(f"警告: 字段 '{key}' 未在 {cls._label} 中定义，已忽略")
        
        query = (
            f"MATCH (a:{start._label}), (b:{end._label}) "
            f"WHERE a.{pk_s}=$pk_s AND b.{pk_e}=$pk_e "
            f"MERGE (a)-[r:{cls._label}]->(b) "
            f"SET r += $props "
            f"RETURN r"
        )
        params = {"pk_s": getattr(start, pk_s),
                  "pk_e": getattr(end, pk_e),
                  "props": processed_props}
        
        cls._meta.graph_engine.verbose_print(query, params)
        with cls.driver().session() as s:
            results = s.run(query, params or {})
            result = results.single()["r"]
        
        for k, v in result.items():
            setattr(cls, k, v)
        return cls

    @classmethod
    def batch_create(
        cls, 
        relationships: List[Tuple[BaseNodeModel, BaseNodeModel, Optional[Dict]]]
        ):
        ''' 批量插入关系对
        ```cypher
        UNWIND $rows AS row
        MATCH (t:Tag {tag_id: row.tag_id})
        MATCH (c:Case {case_id: row.case_id})
        MERGE (t)-[r:Related]->(c)
        SET r += row.props         
        RETURN count(r) AS created
        ```
    
        '''

        start, end, _ = relationships[0]

        pk_s = next(f for f in start._fields.values() if f.primary_key).name
        pk_e = next(f for f in end._fields.values() if f.primary_key).name

        row_params = []
        for start, end, props in relationships:
            row_params.append({
                pk_s: getattr(start, pk_s),
                pk_e: getattr(end, pk_e),
                "props": props or {}
            })

        query = (
            f"UNWIND $rows AS row "
            f"MATCH (a:{start._label}), (b:{end._label}) "
            f"WHERE a.{pk_s}=row.{pk_s} AND b.{pk_e}=row.{pk_e} "
            f"MERGE (a)-[r:{cls._label}]->(b) "
            f"SET r += row.props "
            f"RETURN r "
        )

        params = {"rows": row_params}


        cls._meta.graph_engine.verbose_print(query, params)

        with cls.driver().session() as s:
            records = s.run(query, params)
            return ListResult(cls(**dict(record["r"])) for record in records)

        # instances = []
        # for start, end, props in relationships:
        #     instances.append(cls.create(start, end, props))
        # return ListResult(instances)
        


    # ---------- 删 ----------
    @classmethod
    def delete(cls, start: BaseNodeModel, end: BaseNodeModel):
        pk_s = next(f for f in start._fields.values() if f.primary_key).name
        pk_e = next(f for f in end._fields.values() if f.primary_key).name
        query = (
            f"MATCH (a:{start._label})-[r:{cls._label}]->(b:{end._label}) "
            f"WHERE a.{pk_s}=$pk_s AND b.{pk_e}=$pk_e "
            f"DELETE r "
            f"RETURN count(r) as deleted_count"
        )
        params = {"pk_s": getattr(start, pk_s),
                  "pk_e": getattr(end, pk_e)}
        
        cls._meta.graph_engine.verbose_print(query, params)

        with cls._meta.graph_engine.driver.session() as session:
            result = session.run(query, params)
            record = result.single()          
            deleted = record["deleted_count"]
        return deleted

    # ---------- 工具 ----------
    def dicts(self):
        return {k: v for k, v in self.__dict__.items() if not k.startswith("_")}

    def __repr__(self):
        return f"<{self._rel_type} {self.dicts()}>"