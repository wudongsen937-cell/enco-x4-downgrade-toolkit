#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OPPO Enco X4 固件降级代理（Windows / Linux / macOS 均可）。

用法：
  python x4_downgrade_proxy.py 128
  python x4_downgrade_proxy.py 130

前置条件：
  1. 手机安装同目录下的 heymelody_downgrade.apk（需卸载官方欢律）。
  2. 手机 Wi-Fi 手动代理指向本电脑 IP:8090。
  3. 耳机电量 > 50%，充电盒开盖、耳机在盒内。

原理：欢律降级版把固件接口改成 http://iot-earbud-cn.heytapmobi.com/...，
本代理截获 /v1/earphone/firmwareInfo，返回一个伪造的“新版本”响应，
并把下载指向本地旧固件；其余请求透明转发到 OPPO 官方服务器。
HTTPS 请求走 CONNECT 隧道透传，保证手机其他应用联网正常。
"""
import hashlib
import json
import os
import select
import socket
import sys
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = 8090
PRODUCT_ID = '06EC10'
REAL_API_HOST = 'iot-earbuds-cn.allawntech.com'

def local_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(('8.8.8.8', 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return '127.0.0.1'

LOCAL_IP = local_ip()
FIRMWARE_URL = 'http://%s:%d/firmware.bin' % (LOCAL_IP, PORT)
TARGET_VERSION = sys.argv[1] if len(sys.argv) > 1 else '112'
HERE = os.path.dirname(os.path.abspath(__file__))
FW_PATH = os.path.join(HERE, 'firmware', 'x4_%s.bin' % TARGET_VERSION)


def firmware_meta():
    if not os.path.exists(FW_PATH):
        raise SystemExit('未找到固件：%s' % FW_PATH)
    data = open(FW_PATH, 'rb').read()
    return {
        'firmwareSHA256': hashlib.sha256(data).hexdigest(),
        'name': '1_all_999_0.bin',
        'size': str(len(data)),
        'url': FIRMWARE_URL,
    }


META = firmware_meta()
FAKE_RESPONSE = {
    'code': 0,
    'msg': '成功',
    'data': {
        'content': [META],
        'name': 'OPPO Enco X4',
        'productId': PRODUCT_ID,
        'updateInfo': '回退固件到 V%s' % TARGET_VERSION,
        'version': TARGET_VERSION,
    },
}


def forward(method, url, body, headers):
    """把非固件请求透明转发到官方服务器，保留 app 的签名头。"""
    skip = {'host', 'content-length', 'connection', 'accept-encoding', 'proxy-authorization'}
    hdr = {k: v for k, v in headers.items() if k.lower() not in skip}
    req = urllib.request.Request(url, data=body if method == 'POST' else None,
                                 headers=hdr, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(), r.headers.get('Content-Type', 'application/octet-stream')
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get('Content-Type', 'application/json;charset=utf-8')
    except Exception as e:
        return 502, json.dumps({'code': -1, 'msg': str(e)}).encode(), 'application/json;charset=utf-8'


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        sys.stderr.write('[%s] %s\n' % (self.address_string(), fmt % args))

    def _send(self, status, body, ctype='application/octet-stream'):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Connection', 'keep-alive')
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode('utf-8'),
                   'application/json;charset=utf-8')

    def do_CONNECT(self):
        """HTTPS 隧道透传，避免手机上其他应用的加密请求被中断。"""
        try:
            host, port = self.path.rsplit(':', 1)
            upstream = socket.create_connection((host, int(port)), timeout=20)
        except Exception as e:
            print('  CONNECT 失败', self.path, repr(e))
            self.send_error(502)
            return
        self.send_response(200, 'Connection Established')
        self.end_headers()
        self.connection.settimeout(None)
        upstream.settimeout(None)
        try:
            while True:
                readable, _, _ = select.select([self.connection, upstream], [], [])
                for sock in readable:
                    data = sock.recv(65536)
                    if not data:
                        return
                    target = upstream if sock is self.connection else self.connection
                    target.sendall(data)
        except (OSError, ConnectionResetError):
            pass
        finally:
            upstream.close()

    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(length)
        parsed = urlparse(self.path)
        path = parsed.path
        print('POST', path, 'body=', body[:180].decode('utf-8', 'replace'))

        if path.endswith('/v1/earphone/firmwareInfo'):
            try:
                req = json.loads(body.decode('utf-8')) if body else {}
            except Exception:
                req = {}
            pid = req.get('productId', '')
            print('  productId=', pid)
            if pid == PRODUCT_ID:
                print('  -> 伪造更新 V999，实际刷入 V%s' % TARGET_VERSION)
                self._json(FAKE_RESPONSE)
            else:
                self._json({'code': -1, 'msg': 'Device not support!', 'productId': pid})
            return

        if path.endswith('/v1/earphone/new/latestWhiteList'):
            wl = open(os.path.join(HERE, 'whitelist.json'), 'rb').read()
            self._json({
                'code': 0,
                'msg': '成功',
                'data': {
                    'downloadUrl': 'http://%s:%d/whitelist.json' % (LOCAL_IP, PORT),
                    'fileName': 'whitelist.json',
                    'id': 'x4-local',
                    'size': str(len(wl)),
                    'version': 'x4-local',
                },
            })
            return

        url = 'https://%s%s' % (REAL_API_HOST, self.path)
        status, data, ctype = forward('POST', url, body, self.headers)
        self._send(status, data, ctype)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        print('GET', self.path)

        if path.endswith('.headset') or path.endswith('whitelist.json'):
            data = open(os.path.join(HERE, 'whitelist.json'), 'rb').read()
            print('  -> 发送明文白名单 (%d bytes)' % len(data))
            self._send(200, data, 'application/json')
            return

        if path in ('/firmware.bin', '/x4.bin'):
            data = open(FW_PATH, 'rb').read()
            print('  -> 发送固件 V%s (%d bytes)' % (TARGET_VERSION, len(data)))
            self._send(200, data)
            return
        if path == '/':
            self._json({'status': 'ok', 'target': TARGET_VERSION, 'fw': META})
            return

        if self.path.startswith('http://') or self.path.startswith('https://'):
            url = self.path
        else:
            url = 'https://%s%s' % (REAL_API_HOST, self.path)
        status, data, ctype = forward('GET', url, None, self.headers)
        self._send(status, data, ctype)


if __name__ == '__main__':
    print('=' * 60)
    print('Enco X4 降级代理 | 目标 V%s | 监听 0.0.0.0:%d' % (TARGET_VERSION, PORT))
    print('固件文件: %s' % FW_PATH)
    print('SHA256  : %s' % META['firmwareSHA256'])
    print('本机 IP      : %s' % LOCAL_IP)
    print('手机 Wi-Fi 代理 -> %s:%d' % (LOCAL_IP, PORT))
    print('=' * 60)
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
