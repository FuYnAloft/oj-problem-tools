import re
from pathlib import Path
from typing import Any

import requests

_UPLOAD_PARAMS_PATTERN = re.compile(
    r"'folder'\s*:\s*'([^']+)'\s*,\s*'timestamp'\s*:\s*'([^']+)'\s*,\s*'token'\s*:\s*'([^']+)'"
)


class OjClient:
    def __init__(self):
        self.session = requests.Session()

    def login(self, email: str, password: str):
        resp = self.session.post(
            'http://openjudge.cn/api/auth/login/',
            data={
                'email': email,
                'password': password
            },
            timeout=10
        )
        resp.raise_for_status()
        print(resp.json())

    def update_existing_problem(self, group_slug: str, problem_id: int, values: dict[str, Any]):
        url = f'http://{group_slug}.openjudge.cn/api/global-problem/modify/'
        resp = self.session.post(
            url,
            data={
                'privacy': 'private',
                'language': 'zh_CN',
                **values,
                'problemId': problem_id,
            },
            timeout=10
        )
        resp.raise_for_status()
        print(resp.json())

    def get_upload_params(self, group_slug: str, problem_id: int) -> dict[str, str]:
        resp = self.session.get(
            f'http://{group_slug}.openjudge.cn/admin/problems/edit/',
            params={'id': problem_id},
            timeout=10
        )
        resp.raise_for_status()
        match = _UPLOAD_PARAMS_PATTERN.search(resp.text)
        if match is None:
            raise RuntimeError('未在题目编辑页找到测试数据上传参数，可能未登录或没有该题目的管理权限。')
        folder, timestamp, token = match.groups()
        return {'folder': folder, 'timestamp': timestamp, 'token': token}

    def upload_case_file(self, group_slug: str, params: dict[str, str], path: Path):
        with open(path, 'rb') as f:
            resp = self.session.post(
                f'http://{group_slug}.openjudge.cn/api/doajaxfileupload/upload/',
                data=params,
                files={'Filedata': (path.name, f)},
                timeout=60
            )
        resp.raise_for_status()
        if resp.text.strip() == 'Invalid file type.':
            raise RuntimeError(f'服务器拒绝了文件 {path.name}。')
