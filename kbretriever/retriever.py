
from store.models import Tag, Case, Component, Chunk
from store.schemas import CaseEntity, TagEntity, ComponentEntity
from typing import List, Union, Literal
from kbretriever.reranker import SiliconFlowReranker
from config import settings
import pandas as pd


class Retriever:

    @staticmethod
    def _case_to_text(cases: Union[List[CaseEntity], List[dict], CaseEntity, dict]):
        ''' 将案例转换成文本 '''
        if not isinstance(cases, (list, tuple)):
            cases = [cases, ]
        
        text = ""
        for c in cases:
            if isinstance(c, dict):
                text += f"""[{c['name']}]\n{c['code']}\n"""
            else:
                text += f"""[{c.name}]\n{c.code}\n"""

        return text

    @staticmethod
    def _component_to_text(components: Union[List[ComponentEntity], List[dict], ComponentEntity, dict]):
        ''' 将组件转换成文本 '''
        if not isinstance(components, (list, tuple)):
            components = [components, ]
        
        text = ""
        for c in components:
            if isinstance(c, dict):
                text += f"""[{c['name']}]\n{c['propertys']}\n"""
            else:
                text += f"""[{c.name}]\n{c.propertys}\n"""
        return text




    def get_component_detail_by_name(self, name:Union[List[str], str], return_case:bool = False, return_mode:Literal["text", "dict"] = "text"):
        ''' 通过组件名字查询组件的详细信息以及基础用例
        '''
        if isinstance(name, str):
            name = [name]

        components = Component.find(Component.name.in_(name))

        output = []
        if return_case:
            for c in components:
                cases = Component.find_adjacents(
                    Component.component_id == c.component_id,
                    Case.category == "文档案例",
                    node_model="Case",
                    )
                
                if return_mode == "text":
                    component_text = self._component_to_text(components)
                    case_text = self._case_to_text(cases)
                    tmp = f"=================[组件 {c.name} 信息]=================\n{component_text}\n\n{case_text}\n\n"
                else:
                    tmp =  c.dicts()
                    tmp["case"] = cases
                
                output.append(tmp)

        if return_mode == "text":
            return "\n\n".join(output)
        else:
            return output


    def get_components_list(self,  package:Literal["all", "fac", "fuc", "fact"] = "all", return_mode:Literal["text", "dict"] = "text"):
        """获取组件列表"""
        component_list = {
            "fac_list" : ['AntdAccordion', 'AntdAffix', 'AntdAlert', 'AntdAnchor', 'AntdAvatar', 'AntdAvatarGroup', 'AntdBackTop', 'AntdBadge', 'AntdBreadcrumb', 'AntdButton', 'AntdCalendar', 'AntdCard', 'AntdCardGrid', 'AntdCardMeta', 'AntdCarousel', 'AntdCascader', 'AntdCenter', 'AntdCheckableTag', 'AntdCheckbox', 'AntdCheckboxGroup', 'AntdCheckCard', 'AntdCheckCardGroup', 'AntdCol', 'AntdCollapse', 'AntdColorPicker', 'AntdComment', 'AntdCompact', 'AntdConfigProvider', 'AntdContent', 'AntdCopyText', 'AntdCountdown', 'AntdCountup', 'AntdCustomSkeleton', 'AntdDatePicker', 'AntdDateRangePicker', 'AntdDescriptionItem', 'AntdDescriptions', 'AntdDivider', 'AntdDraggerUpload', 'AntdDrawer', 'AntdDropdown', 'AntdEmpty', 'AntdFlex', 'AntdFloatButton', 'AntdFloatButtonGroup', 'AntdFooter', 'AntdForm', 'AntdFormItem', 'AntdHappyProvider', 'AntdHeader', 'AntdIcon', 'AntdImage', 'AntdImageGroup', 'AntdInput', 'AntdInputNumber', 'AntdLayout', 'AntdMentions', 'AntdMenu', 'AntdMessage', 'AntdModal', 'AntdNotification', 'AntdOTP', 'AntdPageHeader', 'AntdPagination', 'AntdParagraph', 'AntdPictureUpload', 'AntdPopconfirm', 'AntdPopover', 'AntdPopupCard', 'AntdProgress', 'AntdQRCode', 'AntdRadioGroup', 'AntdRate', 'AntdResult', 'AntdRibbon', 'AntdRow', 'AntdSegmented', 'AntdSegmentedColoring', 'AntdSelect', 'AntdSider', 'AntdSkeleton', 'AntdSkeletonAvatar', 'AntdSkeletonButton', 'AntdSkeletonImage', 'AntdSkeletonInput', 'AntdSlider', 'AntdSpace', 'AntdSpin', 'AntdSplitter', 'AntdSpoiler', 'AntdStatistic', 'AntdSteps', 'AntdSwitch', 'AntdTable', 'AntdTabs', 'AntdTag', 'AntdText', 'AntdTimeline', 'AntdTimePicker', 'AntdTimeRangePicker', 'AntdTitle', 'AntdTooltip', 'AntdTour', 'AntdTransfer', 'AntdTree', 'AntdTreeSelect', 'AntdUpload', 'AntdWatermark', 'Fragment'],
            "fuc_list" : ['FefferyAPlayer', 'FefferyAutoAnimate', 'FefferyBirdsBackground', 'FefferyBlockColorPicker', 'FefferyBurger', 'FefferyCaptcha', 'FefferyCircleColorPicker', 'FefferyCookie', 'FefferyCountDown', 'FefferyCountUp', 'FefferyCssVar', 'FefferyDeviceDetect', 'FefferyDiv', 'FefferyDocumentVisibility', 'FefferyDownload', 'FefferyDPlayer', 'FefferyEventListener', 'FefferyExcelPreview', 'FefferyExecuteJs', 'FefferyExternalCss', 'FefferyExternalJs', 'FefferyExtraSpinner', 'FefferyEyeDropper', 'FefferyFancyButton', 'FefferyFancyMessage', 'FefferyFancyNotification', 'FefferyFormatBytes', 'FefferyFormatNumber', 'FefferyFullscreen', 'FefferyGeolocation', 'FefferyGithubColorPicker', 'FefferyGrid', 'FefferyGridItem', 'FefferyGuide', 'FefferyHexColorPicker', 'FefferyHighlightWords', 'FefferyIdle', 'FefferyImagePaste', 'FefferyInViewport', 'FefferyJsonViewer', 'FefferyKeyPress', 'FefferyLazyLoad', 'FefferyListenDrag', 'FefferyListenDrop', 'FefferyListenElementSize', 'FefferyListenPaste', 'FefferyListenScroll', 'FefferyListenUnload', 'FefferyLocation', 'FefferyMotion', 'FefferyMousePosition', 'FefferyMusicPlayer', 'FefferyQRCode', 'FefferyRawHTML', 'FefferyReload', 'FefferyResizable', 'FefferyResponsive', 'FefferyRgbColorPicker', 'FefferyScroll', 'FefferyScrollbars', 'FefferySessionStorage', 'FefferySetTitle', 'FefferyShadowDom', 'FefferyShortcutPanel', 'FefferySliderCaptcha', 'FefferySticky', 'FefferyStyle', 'FefferyTextSelection', 'FefferyTimeout', 'FefferyTopProgress', 'FefferyTwitterColorPicker', 'FefferyVirtualList', 'FefferyWebSocket', 'FefferyWheelColorPicker', 'FefferyWindowSize', 'FefferyWordPreview'],
            "fact_list" : ['AntdArea', 'AntdBar', 'AntdBidirectionalBar', 'AntdBox', 'AntdBullet', 'AntdChord', 'AntdColumn', 'AntdDualAxes', 'AntdFunnel', 'AntdGauge', 'AntdHeatmap', 'AntdHistogram', 'AntdLine', 'AntdLiquid', 'AntdPie', 'AntdProgress', 'AntdRadar', 'AntdRingProgress', 'AntdRose', 'AntdSankey', 'AntdScatter', 'AntdStock', 'AntdTinyArea', 'AntdTinyColumn', 'AntdTinyLine', 'AntdTreemap', 'AntdViolin', 'AntdWaterfall', 'AntdWordCloud'],
        }

        if return_mode == "dict":
            if package == "all":
                return component_list
            else:
                return component_list[package + "_list"]

        else:
            output = []
            if package == "all":
                for p in ["fac", "fuc", "fact"]:
                    output += [f"[{p}组件列表]\n{', '.join(component_list[p + '_list'])}\n\n", ]
            else:
                output +=  [f"[{package }组件列表]\n{', '.join(component_list[package  + '_list'])}\n\n", ]

            return "\n\n".join(output)

            

    def basic_semantic_retrieve(self, query:str, top_k=5, target:Literal["tag", "component", "case"] = "tag"):
        ''' 基础版本的语义检索，'''
        if target == "tag":
            category = [ "场景标签", "功能标签"]
            orm = Tag
            pk = Tag.tag_id
            EntitySchema = TagEntity

        elif target == "case":
            category = ["文档案例", "项目案例"]
            orm = Case
            pk = Case.case_id
            EntitySchema = CaseEntity

        else:
            category = ["FAC组件", "FUC组件", "FACT组件"]
            orm = Component
            pk = Component.component_id
            EntitySchema = Component

        ids = [
            f.id for f in 
            Chunk.retrieve(Chunk.category.in_(category), query_texts=query, top_k=top_k, )
        ]

        nodes = orm.find(pk.in_(ids))
        return [EntitySchema(**c.dicts()) for c in nodes]


    def retrieve_deeplevel(self, query: str, top_k_cases: int = 20, top_k_tags: int = 10, use_reranker:bool = False, 
                           return_components: bool =False, return_mode:Literal["text", "dict"] = "text"):
        ''' 通过语义获取最相似的案例(深度检索版)
        '''

        ## 通过标签检索案例
        scene_tags = Chunk.retrieve(Chunk.category == "场景标签", query_texts=query, top_k=top_k_tags)
        module_tags = Chunk.retrieve(Chunk.category == "功能标签", query_texts=query, top_k=top_k_tags)
        case_from_tag_ids = [
            f.get("case_id", "") for f in 
            Tag.find_adjacents(
                Tag.tag_id.in_([f.id for f in scene_tags + module_tags]), 
                node_model=Case,
                depth=2)
        ]

        ##  向量检索最相似的项目案例
        case_from_query_ids = Chunk.retrieve(
            Chunk.category == "项目案例", 
            query_texts=query, 
            top_k=top_k_tags
        ).ids()

   
        ## 案例去重
        all_case_ids = list(set(case_from_tag_ids + case_from_query_ids))

        ## 获取案例的相似度得分
        case_chunk = Chunk.retrieve(
                Chunk.chunk_id.in_(all_case_ids), 
                query_texts=query, 
                top_k=len(all_case_ids),
            )

        ## 案例精排
        if use_reranker:
            reranker = SiliconFlowReranker(api_key=settings.SILICONFLOW_API_KEY)
            rerank_result = reranker.rerank(query, case_chunk.documents())
            all_case_ids_rerank = [case_chunk.ids()[f["index"]] for f in rerank_result]
        else:
            all_case_ids_rerank = case_chunk.ids()

        case_ids_rerank = all_case_ids_rerank[:top_k_cases]

        cases_info = [CaseEntity(**c) for c in Case.find(Case.case_id.in_(case_ids_rerank)).dicts()]

        components_info = []
        if return_components:
            components_info = [
                ComponentEntity(**c) for c in             
                Case.find_adjacents(
                    Case.case_id.in_(case_ids_rerank), 
                    node_model=Component,
                    depth=2
                )
            ]

        if return_mode == "text":
            cases_text = self._case_to_text(cases_info) 
            components_text = self._component_to_text(components_info)

            return  f"""{cases_text}\n\n{components_text}"""
        
        else:
            return {
                "case": [c.model_dump() for c in cases_info], 
                "component":[c.model_dump() for c in components_info]
            }













