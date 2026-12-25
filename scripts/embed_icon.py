"""Embed multi-size vein.ico into a Windows PE executable using BeginUpdateResourceW."""

import ctypes
import os
from ctypes import wintypes
import struct
import sys

RT_ICON = 3
RT_GROUP_ICON = 14
LANG_NEUTRAL = 0x0409

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.BeginUpdateResourceW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
kernel32.BeginUpdateResourceW.restype = wintypes.HANDLE
kernel32.UpdateResourceW.argtypes = [
    wintypes.HANDLE,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.WORD,
    wintypes.LPVOID,
    wintypes.DWORD,
]
kernel32.UpdateResourceW.restype = wintypes.BOOL
kernel32.EndUpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.BOOL]
kernel32.EndUpdateResourceW.restype = wintypes.BOOL


def make_int_resource(i):
  return ctypes.cast(ctypes.c_void_p(i & 0xFFFF), wintypes.LPCWSTR)


def embed_icon(exe_path, ico_path):
  exe_path = os.path.abspath(exe_path)  # BeginUpdateResourceW needs an absolute path
  with open(ico_path, "rb") as f:
    data = f.read()
  reserved, icon_type, count = struct.unpack_from("<HHH", data, 0)
  assert reserved == 0 and icon_type == 1 and count > 0, "invalid .ico file"

  grp_header = struct.pack("<HHH", 0, 1, count)
  grp_entries = bytearray()
  icons = []
  for i in range(count):
    off = 6 + i * 16
    w, h, colors, rsv, planes, bit_count, bytes_in_res, img_off = struct.unpack_from("<BBBBHHII", data, off)
    icon_bytes = data[img_off : img_off + bytes_in_res]
    icon_id = i + 1
    grp_entries.extend(struct.pack("<BBBBHHIH", w, h, colors, rsv, planes, bit_count, bytes_in_res, icon_id))
    icons.append((icon_id, icon_bytes))

  grp_data = grp_header + bytes(grp_entries)

  h_upd = kernel32.BeginUpdateResourceW(exe_path, False)
  if not h_upd:
    raise ctypes.WinError(ctypes.get_last_error())
  ok = False
  try:
    for icon_id, icon_bytes in icons:
      buf = ctypes.create_string_buffer(icon_bytes, len(icon_bytes))
      if not kernel32.UpdateResourceW(
          h_upd, make_int_resource(RT_ICON), make_int_resource(icon_id), LANG_NEUTRAL, buf, len(icon_bytes)
      ):
        raise ctypes.WinError(ctypes.get_last_error())
    grp_buf = ctypes.create_string_buffer(grp_data, len(grp_data))
    if not kernel32.UpdateResourceW(
        h_upd, make_int_resource(RT_GROUP_ICON), make_int_resource(1), LANG_NEUTRAL, grp_buf, len(grp_data)
    ):
      raise ctypes.WinError(ctypes.get_last_error())
    ok = True
  finally:
    if not kernel32.EndUpdateResourceW(h_upd, not ok):
      raise ctypes.WinError(ctypes.get_last_error())
  print(f"Embedded {count} icon sizes into {exe_path}")


if __name__ == "__main__":
  embed_icon(sys.argv[1], sys.argv[2])
