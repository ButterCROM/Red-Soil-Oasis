"""绑定 MCP 目标文档后再调用图层工具。"""
from contextlib import contextmanager
from System.Drawing import Color

_doc = None


def bind(doc, config):
    global _doc, _config
    _doc, _config = doc, config


def index(name):
    i = _doc.Layers.FindByFullPath(name, -1)
    if i < 0:
        raise KeyError(name)
    return i


def init_layers():
    for name, rgb in _config.LAYERS.items():
        if _doc.Layers.FindByFullPath(name, -1) < 0:
            if _doc.Layers.Add(name, Color.FromArgb(*rgb)) < 0:
                raise RuntimeError(name)


def objects(name):
    return list(_doc.Objects.FindByLayer(_doc.Layers[index(name)]) or [])


def clear_layer(layer_name):
    targets = objects(layer_name)
    if any(o.IsReference or o.IsLocked for o in targets):
        raise RuntimeError("图层含锁定或引用对象 " + layer_name)
    for obj in targets:
        if not _doc.Objects.Delete(obj.Id, True):
            raise RuntimeError(str(obj.Id))
    return len(targets)


@contextmanager
def LayerContext(layer_name):
    layers = _doc.Layers
    old = layers.CurrentLayerIndex
    target = index(layer_name)
    if target != old and not layers.SetCurrentLayerIndex(target, True):
        raise RuntimeError(layer_name)
    try:
        yield target
    finally:
        if layers.CurrentLayerIndex != old and not layers.SetCurrentLayerIndex(old, True):
            raise RuntimeError("无法恢复原图层")
