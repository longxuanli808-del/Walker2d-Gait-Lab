'use strict';

// Standalone GLB 2.0 export for the B2 rigid-part model. Local transforms keep
// the named joint pivots editable. Three and glTF both use a right-handed Y-up frame.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const T = require('../b2/three/three.min.js');

const pad4 = byteCount => (-byteCount) & 3;

module.exports = function exportModel(root, filename) {
  const doc = {
    asset: {version: '2.0', generator: 'B2 articulated character preview'},
    scene: 0, scenes: [{name: root.name || 'B2', nodes: [0]}],
    nodes: [], meshes: [], materials: [], accessors: [], bufferViews: [], buffers: []
  };
  const geometryIds = new Map(), materialIds = new Map(), meshIds = new Map();
  const chunks = [];
  let offset = 0, triangles = 0;

  // Components are already in little-endian order on the target Node platforms.
  function accessor(data, type, min, max) {
    const vertex = type === 'VEC3';
    const view = {buffer: 0, byteOffset: offset, byteLength: data.byteLength,
      target: vertex ? 34962 : 34963};
    const ref = {bufferView: doc.bufferViews.push(view) - 1,
      componentType: vertex ? 5126 : data instanceof Uint16Array ? 5123 : 5125,
      count: data.length / (vertex ? 3 : 1), type, min, max};
    const padding = pad4(data.byteLength);
    chunks.push(Buffer.from(data.buffer, data.byteOffset, data.byteLength), Buffer.alloc(padding));
    offset += data.byteLength + padding;
    return doc.accessors.push(ref) - 1;
  }

  function geometry(g) {
    if (geometryIds.has(g)) return geometryIds.get(g);
    const p = g.getAttribute('position'), n = g.getAttribute('normal');
    assert(p?.itemSize === 3 && p.count > 0, 'Missing mesh positions');
    if (n) assert(n.itemSize === 3 && n.count === p.count);
    const length = g.index ? g.index.count : p.count;
    const start = g.drawRange.start, end = Math.min(start + g.drawRange.count, length);
    assert(start >= 0 && (end - start) % 3 === 0, 'Incomplete triangles');

    // Quantize before detecting collapsed triangles. Omit unused vertices and
    // preserve separate vertices on sharp edges, even where positions coincide.
    const points = new Array(p.count);
    const indices = [], positions = [], normals = [], remap = new Map();
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
    const normal = new T.Vector3(), edge = new T.Vector3(), face = new T.Vector3();
    function index(i) {
      const id = g.index ? g.index.getX(i) : i;
      assert(Number.isInteger(id) && id >= 0 && id < p.count, 'Invalid triangle index');
      if (!points[id]) {
        const a = new T.Vector3().fromBufferAttribute(p, id).toArray().map(Math.fround);
        assert(a.every(Number.isFinite), 'Invalid mesh position');
        points[id] = new T.Vector3(...a);
      }
      return id;
    }
    function emit(id) {
      if (!remap.has(id)) {
        remap.set(id, remap.size);
        const point = points[id].toArray();
        positions.push(...point);
        for (let k = 0; k < 3; k++) {
          min[k] = Math.min(min[k], point[k]);
          max[k] = Math.max(max[k], point[k]);
        }
        if (n) normal.fromBufferAttribute(n, id);
        if (!n || !(normal.lengthSq() > 0)) normal.copy(face);
        normal.normalize();
        assert(normal.toArray().every(Number.isFinite), 'Invalid mesh normal');
        normals.push(normal.x, normal.y, normal.z);
      }
      indices.push(remap.get(id));
    }
    for (let i = start; i < end; i += 3) {
      const a = index(i), b = index(i + 1), c = index(i + 2);
      face.subVectors(points[b], points[a]).cross(edge.subVectors(points[c], points[a]));
      if (face.lengthSq() === 0) continue;
      emit(a); emit(b); emit(c);
    }
    assert(indices.length > 0, 'No nondegenerate triangles in ' + g.name);
    // glTF reserves the all-ones index value for primitive restart.
    const Index = remap.size <= 65535 ? Uint16Array : Uint32Array;
    const ref = {
      attributes: {POSITION: accessor(new Float32Array(positions), 'VEC3', min, max),
                   NORMAL: accessor(new Float32Array(normals), 'VEC3')},
      indices: accessor(new Index(indices), 'SCALAR')
    };
    geometryIds.set(g, ref);
    return ref;
  }

  function material(m) {
    if (materialIds.has(m)) return materialIds.get(m);
    assert(m?.isMeshStandardMaterial && !m.map, 'Expected one untextured MeshStandardMaterial');
    const baseColorFactor = [...m.color.toArray(), m.opacity];
    assert([...baseColorFactor, m.metalness, m.roughness].every(v => v >= 0 && v <= 1));
    const mat = {
      name: m.name || 'B2 ' + m.color.getHexString(),
      pbrMetallicRoughness: {baseColorFactor, metallicFactor: m.metalness, roughnessFactor: m.roughness}
    };
    if (m.side === T.DoubleSide) mat.doubleSided = true;
    if (m.transparent) mat.alphaMode = 'BLEND';
    if (m.emissive.getHex()) mat.emissiveFactor = m.emissive.clone().multiplyScalar(m.emissiveIntensity).toArray();
    const id = doc.materials.push(mat) - 1;
    materialIds.set(m, id);
    return id;
  }

  function node(obj) {
    const id = doc.nodes.length;
    const entry = {
      name: obj.name || (obj.isMesh ? 'Part ' : 'Pivot ') + id,
      translation: obj.position.toArray(), rotation: obj.quaternion.clone().normalize().toArray(),
      scale: obj.scale.toArray()
    };
    assert([...entry.translation, ...entry.rotation, ...entry.scale].every(Number.isFinite));
    doc.nodes.push(entry);
    if (obj.isMesh) {
      const ref = geometry(obj.geometry), m = material(obj.material), key = ref.indices + '/' + m;
      if (!meshIds.has(key)) {
        const mesh = {name: entry.name, primitives: [{...ref, material: m}]};
        meshIds.set(key, doc.meshes.push(mesh) - 1);
      }
      entry.mesh = meshIds.get(key);
      triangles += doc.accessors[ref.indices].count / 3;
    }
    if (obj.children.length) entry.children = obj.children.map(node);
    return id;
  }

  node(root);
  assert(triangles > 0, 'Empty character hierarchy');
  doc.buffers.push({byteLength: offset});
  const json = Buffer.from(JSON.stringify(doc), 'utf8');
  const jsonLength = json.length + pad4(json.length);
  const size = 12 + 8 + jsonLength + 8 + offset;
  const header = Buffer.alloc(20), bin = Buffer.alloc(8);
  header.write('glTF');
  header.writeUInt32LE(2, 4);
  header.writeUInt32LE(size, 8);
  header.writeUInt32LE(jsonLength, 12);
  header.write('JSON', 16);
  bin.writeUInt32LE(offset, 0);
  bin.writeUInt32LE(0x004e4942, 4);
  const output = Buffer.concat([header, json, Buffer.alloc(pad4(json.length), 0x20), bin, ...chunks]);
  assert.equal(output.length, size);
  fs.writeFileSync(filename, output);
  return {bytes: size, nodes: doc.nodes.length, meshes: doc.meshes.length,
    geometries: geometryIds.size, materials: doc.materials.length, triangles};
};
