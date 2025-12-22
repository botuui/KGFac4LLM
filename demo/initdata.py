import os
import sys

sys.path.append( os.getcwd() )


import json
from kgcore.store.init_db import init_db
from kgcore.store.models import Case, Tag, Component, Related, Chunk
from kgcore.store.schemas import TagEntity, CaseEntity, ComponentEntity, ChunkSchema
from tqdm import tqdm
from kgcore.utils.xml_parse import parse_case_xml, parse_component_xml
import pandas as pd
import datetime

#### 初始化数据库
init_db()


### ==================================  Tag数据 ==================================

with open("cache/tag_extend.jsonl", "r", encoding="utf-8") as file:
    tags = [json.loads(f) for f in  file.readlines()]

tag_nodes = []
tag_vectors = []
tag_documents = []
for tag in tags:
    tag_nodes.append(TagEntity(**tag).model_dump())
    tag_vectors.append(ChunkSchema(
        chunk_id=tag["tag_id"],
        doc_id="",
        project_id="PJ000001",
        category=tag["category"] + "标签",
        ).model_dump()
    )
    tag_documents.append(tag["name"] + "\n\n" + tag["desc"])



Tag.batch_create(tag_nodes)
Chunk.bulk_add(documents=tag_documents, metadatas=tag_vectors, batch_size=64)


### ==================================  构建 组件 和 文档案例 信息 ==================================
fac_list =  ['AntdAccordion', 'AntdAffix', 'AntdAlert', 'AntdAnchor', 'AntdAvatar', 'AntdAvatarGroup', 'AntdBackTop', 'AntdBadge', 'AntdBreadcrumb', 'AntdButton', 'AntdCalendar', 'AntdCard', 'AntdCardGrid', 'AntdCardMeta', 'AntdCarousel', 'AntdCascader', 'AntdCenter', 'AntdCheckableTag', 'AntdCheckbox', 'AntdCheckboxGroup', 'AntdCheckCard', 'AntdCheckCardGroup', 'AntdCol', 'AntdCollapse', 'AntdColorPicker', 'AntdComment', 'AntdCompact', 'AntdConfigProvider', 'AntdContent', 'AntdCopyText', 'AntdCountdown', 'AntdCountup', 'AntdCustomSkeleton', 'AntdDatePicker', 'AntdDateRangePicker', 'AntdDescriptionItem', 'AntdDescriptions', 'AntdDivider', 'AntdDraggerUpload', 'AntdDrawer', 'AntdDropdown', 'AntdEmpty', 'AntdFlex', 'AntdFloatButton', 'AntdFloatButtonGroup', 'AntdFooter', 'AntdForm', 'AntdFormItem', 'AntdHappyProvider', 'AntdHeader', 'AntdIcon', 'AntdImage', 'AntdImageGroup', 'AntdInput', 'AntdInputNumber', 'AntdLayout', 'AntdMentions', 'AntdMenu', 'AntdMessage', 'AntdModal', 'AntdNotification', 'AntdOTP', 'AntdPageHeader', 'AntdPagination', 'AntdParagraph', 'AntdPictureUpload', 'AntdPopconfirm', 'AntdPopover', 'AntdPopupCard', 'AntdProgress', 'AntdQRCode', 'AntdRadioGroup', 'AntdRate', 'AntdResult', 'AntdRibbon', 'AntdRow', 'AntdSegmented', 'AntdSegmentedColoring', 'AntdSelect', 'AntdSider', 'AntdSkeleton', 'AntdSkeletonAvatar', 'AntdSkeletonButton', 'AntdSkeletonImage', 'AntdSkeletonInput', 'AntdSlider', 'AntdSpace', 'AntdSpin', 'AntdSplitter', 'AntdSpoiler', 'AntdStatistic', 'AntdSteps', 'AntdSwitch', 'AntdTable', 'AntdTabs', 'AntdTag', 'AntdText', 'AntdTimeline', 'AntdTimePicker', 'AntdTimeRangePicker', 'AntdTitle', 'AntdTooltip', 'AntdTour', 'AntdTransfer', 'AntdTree', 'AntdTreeSelect', 'AntdUpload', 'AntdWatermark', 'Fragment']
fuc_list = ['FefferyAPlayer', 'FefferyAutoAnimate', 'FefferyBirdsBackground', 'FefferyBlockColorPicker', 'FefferyBurger', 'FefferyCaptcha', 'FefferyCircleColorPicker', 'FefferyCookie', 'FefferyCountDown', 'FefferyCountUp', 'FefferyCssVar', 'FefferyDeviceDetect', 'FefferyDiv', 'FefferyDocumentVisibility', 'FefferyDownload', 'FefferyDPlayer', 'FefferyEventListener', 'FefferyExcelPreview', 'FefferyExecuteJs', 'FefferyExternalCss', 'FefferyExternalJs', 'FefferyExtraSpinner', 'FefferyEyeDropper', 'FefferyFancyButton', 'FefferyFancyMessage', 'FefferyFancyNotification', 'FefferyFormatBytes', 'FefferyFormatNumber', 'FefferyFullscreen', 'FefferyGeolocation', 'FefferyGithubColorPicker', 'FefferyGrid', 'FefferyGridItem', 'FefferyGuide', 'FefferyHexColorPicker', 'FefferyHighlightWords', 'FefferyIdle', 'FefferyImagePaste', 'FefferyInViewport', 'FefferyJsonViewer', 'FefferyKeyPress', 'FefferyLazyLoad', 'FefferyListenDrag', 'FefferyListenDrop', 'FefferyListenElementSize', 'FefferyListenPaste', 'FefferyListenScroll', 'FefferyListenUnload', 'FefferyLocation', 'FefferyMotion', 'FefferyMousePosition', 'FefferyMusicPlayer', 'FefferyQRCode', 'FefferyRawHTML', 'FefferyReload', 'FefferyResizable', 'FefferyResponsive', 'FefferyRgbColorPicker', 'FefferyScroll', 'FefferyScrollbars', 'FefferySessionStorage', 'FefferySetTitle', 'FefferyShadowDom', 'FefferyShortcutPanel', 'FefferySliderCaptcha', 'FefferySticky', 'FefferyStyle', 'FefferyTextSelection', 'FefferyTimeout', 'FefferyTopProgress', 'FefferyTwitterColorPicker', 'FefferyVirtualList', 'FefferyWebSocket', 'FefferyWheelColorPicker', 'FefferyWindowSize', 'FefferyWordPreview']
fact_list = ['AntdArea', 'AntdBar', 'AntdBidirectionalBar', 'AntdBox', 'AntdBullet', 'AntdChord', 'AntdColumn', 'AntdDualAxes', 'AntdFunnel', 'AntdGauge', 'AntdHeatmap', 'AntdHistogram', 'AntdLine', 'AntdLiquid', 'AntdPie', 'AntdProgress', 'AntdRadar', 'AntdRingProgress', 'AntdRose', 'AntdSankey', 'AntdScatter', 'AntdStock', 'AntdTinyArea', 'AntdTinyColumn', 'AntdTinyLine', 'AntdTreemap', 'AntdViolin', 'AntdWaterfall', 'AntdWordCloud']


with open("cache/extract_logs.jsonl", "r", encoding="utf-8") as file:
    offline_extract_logs = [json.loads(f) for f in  file.readlines()]

comp_nodes = []
case_nodes = []
compcase_vectors = []
compcase_documents = []
for task in tqdm(offline_extract_logs, total=len(offline_extract_logs), desc="Build Component"):
    if task["task_type"] == "DocComponent":
        with open(task["tgt_path"], "r", encoding="utf-8") as file:
            xml_content = file.read()

        component = parse_component_xml(xml_content)

        if component["name"] in fac_list:
            component_category = "FAC组件"
        
        elif component["name"] in fuc_list:
            component_category = "FUC组件"
        
        else:
            component_category = "FACT组件"

        comp_node = ComponentEntity(
            component_id= "Component" + task["task_id"],
            name=component["name"],
            desc=component["description"],
            ver=component["version"],
            propertys=component["attributes"],
            doc_id=task["task_id"],
            category=component_category
        ).model_dump()

        comp_vector = ChunkSchema(
            chunk_id= "Component" + task["task_id"],
            doc_id=task["task_id"],
            project_id="PJ000001",
            category=component_category,
            deleted  = 0,
        ).model_dump()
        comp_document = component["name"] + "\n\n"+ component["description"]

        comp_nodes.append(comp_node)
        compcase_vectors.append(comp_vector)
        compcase_documents.append(comp_document)



    elif task["task_type"] == "DocCase":
        with open(task["tgt_path"], "r", encoding="utf-8") as file:
            xml_content = file.read()
        cases = parse_case_xml(xml_content)
        for i, case in enumerate(cases):
            case_id = "Case" + task["task_id"] + f"{i + 1:03d}"
            case_node = CaseEntity(
                case_id= case_id,
                name=task["doc_name"].replace(".txt", "") + case["name"],
                desc=case["description"],
                code=case["code"],
                doc_id=task["task_id"],
                category="文档案例"
            ).model_dump()

            case_vector = ChunkSchema(
                chunk_id= case_id,
                doc_id=task["task_id"],
                project_id="PJ000001",
                category="文档案例",
                deleted  = 0,
            ).model_dump()
            case_document = task["doc_name"].replace(".txt", "") + case["name"] + "\n\n"+ case["description"]

            case_nodes.append(case_node)
            compcase_vectors.append(case_vector)
            compcase_documents.append(case_document)

Component.batch_create(comp_nodes)
Case.batch_create(case_nodes)
Chunk.bulk_add(documents=compcase_documents, metadatas=compcase_vectors, batch_size=64)

### ==================================  构建 标签、组件、案例 的关系 ==================================

tags = pd.DataFrame(tags)

relationships = []

##  Tag <-> Case; Tag <-> Component
for task in tqdm(offline_extract_logs, total=len(offline_extract_logs), desc="Build Relationship"):
    with open(task["tgt_path"], "r", encoding="utf-8") as file2:
        xml_content = file2.read()

    if task["task_type"].find("Component") >= 0:
        component = parse_component_xml(xml_content)


        scenes = component["scenes"]
        modules = component["modules"]

        component_id = "Component" + task["task_id"]
        tag_ids =  (
                    tags[(tags["name"].isin(scenes)) & (tags["category"] == "场景")]["tag_id"].tolist() 
                  + tags[(tags["name"].isin(modules )) & (tags["category"] == "功能")]["tag_id"].tolist() 
                )
 
        comp = Component.get(Component.component_id == component_id)
        for tag in Tag.find(Tag.tag_id.in_(tag_ids)):
            relationships.append([
                tag, comp, 
                {"update_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") }
                ])

    else:
        cases = parse_case_xml(xml_content)
        for i, case in enumerate(cases):
            case_id = "Case" + task["task_id"] + f"{i + 1:03d}"
            scenes = case.get("scenes", [])
            modules = case.get("modules", [])
            tag_ids =  (
                        tags[(tags["name"].isin(scenes)) & (tags["category"] == "场景")]["tag_id"].tolist() 
                      + tags[(tags["name"].isin(modules )) & (tags["category"] == "功能")]["tag_id"].tolist() 
                    )
            
            cas = Case.get(Case.case_id == case_id)
            for tag in Tag.find(Tag.tag_id.in_(tag_ids)):
                relationships.append([
                    tag, cas, 
                    {"update_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") }
                    ])



##  Case <-> Component 

def _format_component(content: str):
    if "." in content:
        content = content.split(".")[-1]

    if "_" in content:
        content = content.split("_")[-1]

    if " " in content:
        content = content.split(" ")[-1]    

    return content


logs = pd.DataFrame(offline_extract_logs)
components = (
    logs[logs['task_type'] == "DocComponent"]
    .assign(component_id = lambda df: "Component" + df["task_id"],
            component_name = lambda df: df["doc_name"].str.replace(".txt", ""))
    .reset_index(drop=True)
    [["component_id", "component_name"]]
)
logs = logs[logs["task_type"].str.contains("Case")].to_dict(orient="records")

for task in tqdm(logs, total=len(logs), desc="Build Relation"):
    with open(task["tgt_path"], "r", encoding="utf-8") as file2:
        xml_content = file2.read()
    cases = parse_case_xml(xml_content)

    for i, case in enumerate(cases):
        case_id = "Case" + task["task_id"] + f"{i + 1:03d}"
        comps = case.get("components", [])
        comps = [_format_component(f) for f in comps]

        component_ids = components[components["component_name"].isin(comps)]["component_id"].to_list()

        cas = Case.get(Case.case_id == case_id)
        for comp in Component.find(Component.component_id.in_(component_ids)):
            relationships.append([
                cas, comp, 
                {"update_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") }
                ])            

Related.batch_create(relationships)
    
