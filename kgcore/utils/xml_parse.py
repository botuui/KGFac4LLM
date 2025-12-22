from bs4 import BeautifulSoup


def parse_case_xml(content):

    # with open(xml_file, 'r', encoding='utf-8') as file:
    #     content = file.read()

    # 使用BeautifulSoup解析XML
    soup = BeautifulSoup(content, 'xml')

    cases_info = []
    for case in soup.find_all('case'):
        case_info = {}
        case_info = {
            'name': case.find('name').get_text() if case.find('name') else None,
            'description': case.find('description').get_text() if case.find('description') else None,
            'version': {
                'fac': case.find('fac').get_text() if case.find('fac') else None,
                'fact': case.find('fact').get_text() if case.find('fact') else None,
                'fuc': case.find('fuc').get_text() if case.find('fuc') else None
            },
            'code': case.find('code').get_text() if case.find('code') else None,        
        }


        # 提取scenes信息
        scenes = case.find('scenes')
        if scenes:
            case_info['scenes'] = [scene.get_text() for scene in scenes.find_all('scene')]

        # 提取modules信息
        modules = case.find('modules')
        if modules:
            case_info['modules'] = [module.get_text() for module in modules.find_all('module')]

        # 提取components信息
        components = case.find('components')
        if components:
            case_info['components'] = [component.get_text() for component in components.find_all('component')]

        cases_info.append(case_info)
    
    return cases_info


def parse_component_xml(content):
    # with open(xml_file, 'r', encoding='utf-8') as file:
    #     content = file.read()

    # 使用BeautifulSoup解析XML
    soup = BeautifulSoup(content, 'xml')

    # 提取基本信息
    component_info = {
        'name': soup.find('name').get_text() if soup.find('name') else None,
        'description': soup.find('description').get_text() if soup.find('description') else None,
        'version': soup.find('version').get_text() if soup.find('version') else None,
        'attributes': soup.find('attributes').get_text() if soup.find('attributes') else None,
    }

    # 提取scenes信息
    scenes = soup.find('scenes')
    if scenes:
        component_info['scenes'] = [scene.get_text() for scene in scenes.find_all('scene')]

    # 提取modules信息
    modules = soup.find('modules')
    if modules:
        component_info['modules'] = [module.get_text() for module in modules.find_all('module')]

    return component_info  
