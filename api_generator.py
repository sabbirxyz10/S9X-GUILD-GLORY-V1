# -*- coding: utf-8 -*-
# ==============================================================================
#  S9X GLORY BOT — S9X API Account Generator (Dev: S9X SABBIR)
#  API: https://s9x-ff-guist-genaretor-v5-api.vercel.app/gen
# ==============================================================================
import aiohttp
import asyncio
import time
import json
import base64
import random
import uuid
from typing import List, Dict, Any, Optional, Callable

API_BASE = "https://s9x-ff-guist-genaretor-v5-api.vercel.app"

AES_KEY_HEX = "343e213f444d462a34552b3a54242e34"
AES_IV_HEX  = "747275312a654e217449432e627d6a7e"

REGION_CLIENT_URLS = {
    "IND": "https://clientbp.freefireind.in",
    "BR":  "https://client.us.freefiremobile.com",
    "US":  "https://client.us.freefiremobile.com",
    "NA":  "https://client.us.freefiremobile.com",
    "SAC": "https://client.us.freefiremobile.com",
}
DEFAULT_SERVER_URL = "https://clientbp.ppmainecoonghj.com"


def canonical_region(region: Optional[str]) -> str:
    r = str(region or "BD").strip().upper()
    return "EUROPE" if r == "EU" else (r or "BD")


def _server_url_for(region: str) -> str:
    return REGION_CLIENT_URLS.get(canonical_region(region), DEFAULT_SERVER_URL)


def _default_addrs(region: str):
    if canonical_region(region) == "IND":
        return "", ""
    return "202.81.106.94:39699", "202.81.106.13:39801"


def _decode_jwt_aid(jwt_token: str) -> Optional[str]:
    try:
        parts = str(jwt_token).split(".")
        if len(parts) < 2:
            return None
        p = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p))
        aid = claims.get("account_id")
        return str(aid) if aid else None
    except Exception:
        return None


def _normalize_account(raw: dict, region: str) -> Optional[dict]:
    if not isinstance(raw, dict):
        return None
    uid = str(raw.get("uid") or raw.get("UID") or "").strip()
    pwd = str(raw.get("password") or raw.get("Password") or "").strip()
    if not uid or not pwd:
        return None

    account_id = str(raw.get("account_id") or raw.get("accountId") or uid)
    jwt_tok = str(raw.get("jwt_token") or raw.get("token") or raw.get("jwtToken") or "")
    access_tok = str(raw.get("access_token") or raw.get("accessToken") or "")
    name = str(
        raw.get("Account_name") or raw.get("account_name") or
        raw.get("displayName") or raw.get("nickname") or
        raw.get("name") or f"S9X_{uid[-5:]}"
    )
    if not account_id and jwt_tok:
        account_id = _decode_jwt_aid(jwt_tok) or uid

    func_addr = str(raw.get("functional_addrs") or "")
    info_addr = str(raw.get("informational_addrs") or "")
    if not func_addr or not info_addr:
        func_addr, info_addr = _default_addrs(region)

    aes_ak = str(raw.get("aes_ak") or raw.get("aesAk") or "")
    iv_i   = str(raw.get("iv_i") or raw.get("ivI") or "")
    if not aes_ak or len(aes_ak) != 32:
        aes_ak = AES_KEY_HEX
    if not iv_i or len(iv_i) != 32:
        iv_i = AES_IV_HEX

    server_time = raw.get("server_time") or raw.get("serverTime") or int(time.time())
    try:
        server_time = int(server_time)
    except Exception:
        server_time = int(time.time())

    return {
        "uid": uid, "password": pwd, "account_id": account_id,
        "name": name, "nickname": name,
        "region": canonical_region(region),
        "jwt_token": jwt_tok, "token": jwt_tok, "access_token": access_tok,
        "server_url": _server_url_for(region),
        "functional_addrs": func_addr, "informational_addrs": info_addr,
        "server_time": server_time, "aes_ak": aes_ak, "iv_i": iv_i,
        "level": int(raw.get("level", 2) or 2),
        "exp": int(raw.get("exp", 48) or 48), "likes": 0,
        "release_version": "OB56", "client_version": "1.135.3",
        "client_version_code": "2019121489", "status": "ACTIVE",
        "date_created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def generate_batch(
    count: int = 4, region: str = "BD", prefix: str = "S9X",
    callback: Optional[Callable[[str], None]] = None,
) -> List[Dict[str, Any]]:
    def emit(msg: str):
        if callback:
            try:
                callback(msg)
            except Exception:
                pass

    reg = canonical_region(region)
    emit(f"[S9X API] Requesting {count} guest account(s) -> region={reg}, prefix={prefix or 'S9X'}...")

    url = f"{API_BASE}/gen"
    params = {"region": reg, "count": str(count)}
    if prefix:
        params["prefix"] = str(prefix)

    accounts: List[Dict[str, Any]] = []
    for attempt in range(1, 4):
        if attempt > 1:
            emit(f"[S9X API] Retry {attempt}/3...")
            await asyncio.sleep(1.5)
        try:
            timeout = aiohttp.ClientTimeout(total=90, connect=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params) as resp:
                    if resp.status != 200:
                        txt = (await resp.text())[:160]
                        emit(f"[S9X API] HTTP {resp.status}: {txt}")
                        continue
                    data = await resp.json(content_type=None)
                    if isinstance(data, dict):
                        data = data.get("accounts") or data.get("data") or data.get("result") or []
                    if not isinstance(data, list):
                        emit(f"[S9X API] Unexpected type: {type(data).__name__}")
                        continue
                    for raw in data:
                        if len(accounts) >= count:
                            break
                        acc = _normalize_account(raw, reg)
                        if acc:
                            accounts.append(acc)
                            emit(f"[OK] Account {len(accounts)}/{count}: {acc['name']} (UID: {acc['uid']})")
                    if accounts:
                        break
        except asyncio.TimeoutError:
            emit("[S9X API] Timeout — retrying...")
        except Exception as e:
            emit(f"[S9X API] Error: {type(e).__name__}: {e}")

    if not accounts:
        emit("[S9X API] FAILED — No accounts generated.")
    else:
        emit(f"[S9X API] Done. Generated {len(accounts)}/{count} accounts.")
    return accounts


async def complete_manual_account(
    uid: str, password: str, region: str = "BD",
    callback: Optional[Callable[[str], None]] = None,
) -> Optional[Dict[str, Any]]:
    def emit(msg: str):
        if callback:
            try:
                callback(msg)
            except Exception:
                pass

    reg = canonical_region(region)
    uid_s, pwd_s = str(uid).strip(), str(password).strip()
    if not uid_s or not pwd_s:
        return None

    try:
        from guest_generator import (
            GarenaClient, build_login_and_data_payloads,
            fetch_version_config, registration_lang, REGIONAL_IPS,
        )
    except Exception as e:
        emit(f"[MANUAL] guest_generator import failed: {e}")
        return None

    loop = asyncio.get_running_loop()

    def _sync_complete() -> Optional[dict]:
        api = GarenaClient()
        try:
            release_v, game_version, login_url, gop_url, app_version = fetch_version_config(reg)
        except Exception as e:
            emit(f"[MANUAL] version config failed: {e}")
            return None

        lang = registration_lang(reg)
        eff_rel = release_v or "OB56"
        eff_gv = game_version if str(game_version or "").startswith("1.135") else "1.135.3"
        eff_cvc = "2019121489"

        tok = api.grant_token(int(uid_s), pwd_s, gop_url, app_version, region=reg)
        if not tok:
            emit(f"[MANUAL] token:grant failed: {getattr(api, 'last_error', 'unknown')}")
            return None

        open_id, access_token = tok["open_id"], tok["access_token"]
        platform = tok.get("platform", 4)
        client_ip = random.choice(REGIONAL_IPS.get(reg, REGIONAL_IPS["BD"]))
        device_id = f"Google|{uuid.uuid4()}"

        mp, lp = build_login_and_data_payloads(
            access_token, open_id, platform, eff_gv, lang, reg, client_ip,
            device_id=device_id, client_version_code=eff_cvc,
        )
        res_json = api.major_login(mp, login_url, eff_rel)
        if not res_json:
            emit(f"[MANUAL] MajorLogin failed: {getattr(api, 'last_error', 'unknown')}")
            return None

        def _gd(rj, k):
            if not rj: return None
            v = rj.get(str(k))
            if isinstance(v, dict) and "data" in v: return v["data"]
            if k in rj and not isinstance(rj[k], dict): return rj[k]
            if isinstance(v, dict): return v.get("data")
            return None

        jwt_token = _gd(res_json, 8)
        server_url_raw = _gd(res_json, 10)
        account_id = _gd(res_json, 1) or uid_s
        if not jwt_token:
            emit("[MANUAL] MajorLogin: no token")
            return None
        if not server_url_raw:
            emit("[MANUAL] MajorLogin: no server_url")
            return None

        server_url = str(server_url_raw).rstrip("/")
        if not server_url.startswith(("http://", "https://")):
            server_url = "https://" + server_url

        aes_ak_hex, iv_hex = AES_KEY_HEX, AES_IV_HEX
        if "__RAW_HEX__" in res_json and "__OFFSET__" in res_json:
            try:
                raw = bytes.fromhex(res_json["__RAW_HEX__"])[int(res_json["__OFFSET__"]):]
                off, rf = 0, {}
                while off < len(raw):
                    tag, shift = 0, 0
                    while off < len(raw):
                        b = raw[off]; off += 1
                        tag |= (b & 0x7F) << shift
                        if not (b & 0x80): break
                        shift += 7
                    if tag == 0: break
                    fn, wt = tag >> 3, tag & 7
                    if wt == 0:
                        while off < len(raw):
                            b = raw[off]; off += 1
                            if not (b & 0x80): break
                    elif wt == 2:
                        ln, shift = 0, 0
                        while off < len(raw):
                            b = raw[off]; off += 1
                            ln |= (b & 0x7F) << shift
                            if not (b & 0x80): break
                            shift += 7
                        if off + ln > len(raw): break
                        rf[fn] = raw[off:off + ln]; off += ln
                    elif wt == 1: off += 8
                    elif wt == 5: off += 4
                    else: break
                if isinstance(rf.get(22), (bytes, bytearray)) and len(rf[22]) == 16:
                    aes_ak_hex = rf[22].hex()
                if isinstance(rf.get(23), (bytes, bytearray)) and len(rf[23]) == 16:
                    iv_hex = rf[23].hex()
            except Exception:
                pass

        func_addr, info_addr = _default_addrs(reg)
        level, exp = 2, 48
        nickname = f"S9X_{uid_s[-5:]}"
        try:
            ld = api.get_login_data(lp, jwt_token, server_url, eff_rel)
            if ld:
                def _gf(f, d=None):
                    v = ld.get(str(f), {}).get("data")
                    return v if v is not None else d
                level = int(_gf(6, 2) or 2)
                exp = int(_gf(7, 48) or 48)
                nickname = _gf(4, nickname) or nickname
                func_addr = _gf(14, func_addr) or func_addr
                info_addr = _gf(32, info_addr) or info_addr
                aid_ld = _gf(1)
                if aid_ld: account_id = aid_ld
        except Exception:
            pass

        return {
            "uid": uid_s, "password": pwd_s, "account_id": str(account_id),
            "name": nickname, "nickname": nickname, "region": reg,
            "jwt_token": jwt_token, "token": jwt_token, "access_token": access_token,
            "server_url": server_url,
            "functional_addrs": func_addr, "informational_addrs": info_addr,
            "server_time": int(_gd(res_json, 21) or time.time()),
            "aes_ak": aes_ak_hex, "iv_i": iv_hex,
            "level": level, "exp": exp, "likes": 0,
            "release_version": eff_rel, "client_version": eff_gv,
            "client_version_code": eff_cvc, "status": "ACTIVE",
            "date_created": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    try:
        return await loop.run_in_executor(None, _sync_complete)
    except Exception as e:
        emit(f"[MANUAL] complete error: {e}")
        return None
