/* خريطة العائلات والعلاقات ثلاثية الأبعاد —Three.js r128 */
var bridge, DATA, scene, camera, renderer, controls, raycaster, mouse;
var familyGroups = [], registryGroups = [], personMeshes = [], zahleMeshes = [], linesByType = {};
var paused = false, speed = 0.15, revealStart = 0, relationsVisible = true;
var hovered = null, personGeometry = null, personMaterials = {};

function el(id) { return document.getElementById(id); }

function cssVars(theme) {
  var root = document.documentElement;
  root.style.setProperty('--panel', theme.panel || '#FFFFFF');
  root.style.setProperty('--text', theme.text || '#1E2A3A');
  root.style.setProperty('--border', theme.border || '#CBD5E1');
  root.style.setProperty('--accent', theme.accent || '#065F46');
  root.style.setProperty('--legend-bg', theme.legend_bg || 'rgba(255,255,255,.9)');
  root.style.setProperty('--legend-border', theme.legend_border || 'rgba(212,175,55,.6)');
  root.style.setProperty('--legend-text', theme.text || '#1E2A3A');
  root.style.setProperty('--legend-title', theme.legend_title || '#000000');
}

function labelSprite(text, scale) {
  var canvas = document.createElement('canvas');
  canvas.width = 512; canvas.height = 128;
  var ctx = canvas.getContext('2d');
  ctx.fillStyle = 'rgba(255,255,255,0.88)';
  ctx.roundRect && (ctx.beginPath(), ctx.roundRect(4, 4, 504, 120, 18), ctx.fill());
  ctx.font = 'bold 52px Tahoma, Arial';
  ctx.fillStyle = '#0F3D2E';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.direction = 'rtl';
  ctx.fillText(text, 256, 64);
  var tex = new THREE.CanvasTexture(canvas);
  var sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
  sprite.scale.set(scale * 3.2, scale * 0.8, 1);
  return sprite;
}

function personMaterial(status) {
  if (!personMaterials[status]) {
    var color = (DATA.config.person_colors && DATA.config.person_colors[status]) || '#10B981';
    personMaterials[status] = new THREE.MeshBasicMaterial({ color: color });
  }
  return personMaterials[status];
}

function familyColor(index) {
  var palette = DATA.config.family_colors || [];
  return palette.length ? palette[index % palette.length] : '#0EA5E9';
}

function familySize(family) {
  return (family.registries || []).reduce(function (total, registry) {
    return total + (registry.people || []).length;
  }, 0);
}

function buildFamilies() {
  // الأكبر في المنتصف، ثم الأصغر في حلقات متسعة مهما زاد العدد
  var families = (DATA.families || []).slice().sort(function (a, b) {
    if (!!a.virtual !== !!b.virtual) return a.virtual ? 1 : -1;
    return familySize(b) - familySize(a);
  });
  families.forEach(function (fam, fi) {
    var x = 0, z = 0;
    if (fi > 0) {
      var slot = fi - 1;
      var perRing = 8;
      var ring = Math.floor(slot / perRing) + 1;
      var angle = (slot % perRing / perRing) * Math.PI * 2 + ring * 0.35;
      var ringRadius = ring * 24;
      x = Math.cos(angle) * ringRadius;
      z = Math.sin(angle) * ringRadius;
    }
    var group = new THREE.Group();
    group.position.set(x, 0, z);
    scene.add(group);
    var color = familyColor(fi);
    var sphere = new THREE.Mesh(
      new THREE.SphereGeometry(3, 24, 16),
      new THREE.MeshBasicMaterial({ color: color, transparent: true, opacity: 0.9 })
    );
    sphere.position.y = 0.4;
    group.add(sphere);
    var familyLabel = labelSprite(fam.name, 2.0);
    familyLabel.position.set(0, 0.4, 3.1);
    group.add(familyLabel);
    group.scale.setScalar(0.001);
    familyGroups.push({
      group: group, sphere: sphere, color: color, people: [],
      revealAt: 150 + fi * 90
    });

    var regs = fam.registries || [];
    regs.forEach(function (reg, ri) {
      var ra = (ri / Math.max(1, regs.length)) * Math.PI * 2;
      var rr = 5.5 + (ri % 3) * 2.4;
      var rg = new THREE.Group();
      rg.position.set(Math.cos(ra) * rr, 0, Math.sin(ra) * rr);
      group.add(rg);
      rg.add(labelSprite('سجل ' + reg.number, 1.2));
      rg.scale.setScalar(0.001);
      registryGroups.push({ group: rg, revealAt: 550 + fi * 60 + ri * 100 });

      var people = reg.people || [];
      people.forEach(function (person, pi) {
        var ring = Math.floor(pi / 10);
        var inRing = Math.min(10, people.length - ring * 10);
        var index = pi % 10;
        var pa = (index / Math.max(1, inRing)) * Math.PI * 2 + fi * 0.6 + ri * 0.35;
        var pr = 1.7 + ring * 0.95;
        var mesh = new THREE.Mesh(personGeometry, personMaterial(person.status));
        mesh.position.set(Math.cos(pa) * pr, (ring % 2) * 0.6, Math.sin(pa) * pr);
        mesh.userData = {
          id: person.id, name: person.name, region: person.region,
          status: person.status, statusLabel: person.status_label,
          family: fam.name, registry: reg.number
        };
        mesh.scale.setScalar(0.001);
        rg.add(mesh);
        familyGroups[fi].people.push(mesh);
        personMeshes.push({ mesh: mesh, revealAt: 1000 + fi * 40 + ri * 60 + pi * 8 });
      });
    });
  });
}

function makeLine(a, b, type, dashed) {
  var positions = new Float32Array(6);
  var geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  var color = (DATA.config.relation_colors && DATA.config.relation_colors[type]) || '#F59E0B';
  var material = dashed
    ? new THREE.LineDashedMaterial({ color: color, transparent: true, opacity: 0, dashSize: 0.5, gapSize: 0.35 })
    : new THREE.LineBasicMaterial({ color: color, transparent: true, opacity: 0 });
  var line = new THREE.Line(geometry, material);
  line.userData = { a: a, b: b, type: type, targetOpacity: dashed ? 0.9 : 0.55 };
  line.computeLineDistances && line.computeLineDistances();
  scene.add(line);
  if (!linesByType[type]) linesByType[type] = [];
  linesByType[type].push(line);
  return line;
}

function buildRelations() {
  var byId = {};
  personMeshes.forEach(function (item) { byId[item.mesh.userData.id] = item.mesh; });
  (DATA.relationships || []).forEach(function (rel) {
    var a = byId[rel.source], b = byId[rel.target];
    if (!a || !b) return;
    makeLine(a, b, rel.type, rel.type === 'influence');
  });
}

function makeFamilyLine(personMesh, familySphere, color) {
  var geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(6), 3));
  var material = new THREE.LineBasicMaterial({
    color: color, transparent: true, opacity: 0, depthWrite: false
  });
  var line = new THREE.Line(geometry, material);
  line.userData = { a: personMesh, b: familySphere, type: 'family', targetOpacity: 0.25 };
  scene.add(line);
  if (!linesByType.family) linesByType.family = [];
  linesByType.family.push(line);
  return line;
}

function buildFamilyExtras() {
  familyGroups.forEach(function (entry) {
    var maxRadius = 0;
    entry.people.forEach(function (mesh) {
      var distance = Math.sqrt(mesh.position.x * mesh.position.x +
                               mesh.position.z * mesh.position.z);
      if (distance > maxRadius) maxRadius = distance;
    });
    var ringRadius = Math.max(10, maxRadius + 5);
    var points = [];
    for (var index = 0; index <= 72; index++) {
      var angle = (index / 72) * Math.PI * 2;
      points.push(new THREE.Vector3(
        Math.cos(angle) * ringRadius, -0.6, Math.sin(angle) * ringRadius));
    }
    var ring = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(points),
      new THREE.LineBasicMaterial({
        color: entry.color, transparent: true, opacity: 0.55
      })
    );
    entry.group.add(ring);
    entry.people.forEach(function (mesh) {
      makeFamilyLine(mesh, entry.sphere, entry.color);
    });
  });
}

function buildZahlePoints() {
  var people = DATA.zahle_people || [];
  if (!people.length) return;
  var group = new THREE.Group();
  scene.add(group);
  people.forEach(function (person, index) {
    var angle = (index / people.length) * Math.PI * 2;
    var radius = 13 + (index % 5) * 1.2;
    var mesh = new THREE.Mesh(
      personGeometry,
      new THREE.MeshBasicMaterial({
        color: DATA.config.zahle_color || '#FBBF24'
      })
    );
    mesh.position.set(
      Math.cos(angle) * radius, 1.2 + (index % 3) * 0.5,
      Math.sin(angle) * radius);
    mesh.userData = {
      id: person.id, name: person.name, region: person.region,
      status: 'zahle', statusLabel: person.status_label,
      family: 'زحلة', registry: '—', is_zahle: true
    };
    mesh.scale.setScalar(0.001);
    group.add(mesh);
    zahleMeshes.push({ mesh: mesh, revealAt: 1400 + index * 2 });
  });
}

function updateLines() {
  var va = new THREE.Vector3(), vb = new THREE.Vector3();
  Object.keys(linesByType).forEach(function (type) {
    linesByType[type].forEach(function (line) {
      if (!line.visible) return;
      line.userData.a.getWorldPosition(va);
      line.userData.b.getWorldPosition(vb);
      var arr = line.geometry.attributes.position.array;
      arr[0] = va.x; arr[1] = va.y; arr[2] = va.z;
      arr[3] = vb.x; arr[4] = vb.y; arr[5] = vb.z;
      line.geometry.attributes.position.needsUpdate = true;
      line.geometry.computeBoundingSphere();
      if (line.material.isLineDashedMaterial) line.computeLineDistances();
    });
  });
}

function addOptions(selectId, items) {
  var select = el(selectId);
  items.forEach(function (item) {
    var option = document.createElement('option');
    option.value = item[0];
    option.textContent = item[1];
    select.appendChild(option);
  });
}

function buildControls() {
  var usedStatuses = {};
  personMeshes.forEach(function (item) { usedStatuses[item.mesh.userData.status] = true; });

  addOptions('regionSel', (DATA.regions || []).map(function (region) {
    return [region, region];
  }));
  addOptions('statusSel', Object.keys(usedStatuses).map(function (key) {
    return [key, (DATA.status_labels && DATA.status_labels[key]) || key];
  }));
  addOptions('relationSel', Object.keys(linesByType).map(function (type) {
    return [type, DATA.relation_labels[type] || type];
  }));

  var legend = el('legend');
  var html = '<h4>مفتاح الألوان</h4>';
  Object.keys(usedStatuses).forEach(function (key) {
    var color = (DATA.config.person_colors && DATA.config.person_colors[key]) || '#94A3B8';
    var label = (DATA.status_labels && DATA.status_labels[key]) || key;
    html += '<div class="legend-item"><span class="dot" style="background:' + color + '"></span>' + label + '</div>';
  });
  Object.keys(linesByType).forEach(function (type) {
    var color = (DATA.config.relation_colors && DATA.config.relation_colors[type]) || '#F59E0B';
    var dashed = (type === 'influence') ? ' dashed' : '';
    html += '<div class="legend-item"><span class="line' + dashed + '" style="border-color:' + color + '"></span>' + (DATA.relation_labels[type] || type) + '</div>';
  });
  if ((DATA.zahle_people || []).length) {
    html += '<div class="legend-item" style="border-top:1px dashed rgba(212,175,55,.5);padding-top:6px;margin-top:8px;">'
          + '<span class="dot" style="background:' + (DATA.config.zahle_color || '#FBBF24') + '"></span>'
          + 'بيانات زحلة (طبقة منفصلة غير مضافة للبرنامج)</div>';
  }
  legend.innerHTML = html;
  el('stats').textContent = 'العائلات: ' + DATA.stats.families + ' | الأشخاص: ' + DATA.stats.people + ' | العلاقات: ' + DATA.stats.relationships;
}

function applyFilters(focus) {
  var pn = el('searchPerson').value.trim();
  var region = el('regionSel').value;
  var status = el('statusSel').value;
  var gender = el('genderSel').value;
  var first = null;
  personMeshes.forEach(function (item) {
    var u = item.mesh.userData;
    var ok = (!pn || u.name.indexOf(pn) >= 0) &&
             (!region || u.region === region) &&
             (!status || u.status === status) &&
             (!gender || u.gender === gender);
    item.mesh.visible = ok;
    if (ok && !first) first = item.mesh;
  });
  if (focus && first) {
    var target = new THREE.Vector3(); first.getWorldPosition(target);
    controls.target.copy(target);
    camera.position.set(target.x + 8, target.y + 6, target.z + 8);
    controls.update();
  }
  el('notice').style.display = 'none';
}

function navigate(dx, dy, dz) {
  controls.target.x += dx; controls.target.y += dy; controls.target.z += dz;
  camera.position.x += dx; camera.position.y += dy; camera.position.z += dz;
  controls.update();
}
function zoomBy(factor) {
  var offset = camera.position.clone().sub(controls.target).multiplyScalar(factor);
  camera.position.copy(controls.target).add(offset);
  controls.update();
}
function clearAllFilters() {
  el('searchPerson').value = '';
  ['regionSel', 'statusSel', 'genderSel', 'relationSel'].forEach(function (id) {
    el(id).selectedIndex = 0;
  });
  Object.keys(linesByType).forEach(function (type) {
    linesByType[type].forEach(function (line) { line.visible = true; });
  });
  applyFilters(false);
}

function setupEvents() {
  el('searchPerson').addEventListener('input', function () { applyFilters(true); });
  ['regionSel', 'statusSel', 'genderSel'].forEach(function (id) {
    el(id).addEventListener('change', function () { applyFilters(true); });
  });
  el('relationSel').addEventListener('change', function () {
    var chosen = el('relationSel').value;
    Object.keys(linesByType).forEach(function (type) {
      linesByType[type].forEach(function (line) {
        line.visible = !chosen || type === chosen;
      });
    });
  });
  el('resetBtn').addEventListener('click', function () {
    clearAllFilters(); controls.reset();
  });
  el('leftBtn').addEventListener('click', function () { navigate(-4, 0, 0); });
  el('rightBtn').addEventListener('click', function () { navigate(4, 0, 0); });
  el('upBtn').addEventListener('click', function () { navigate(0, 4, 0); });
  el('downBtn').addEventListener('click', function () { navigate(0, -4, 0); });
  el('zoomInBtn').addEventListener('click', function () { zoomBy(0.82); });
  el('zoomOutBtn').addEventListener('click', function () { zoomBy(1.22); });
  window.addEventListener('keydown', function (event) {
    var key = event.key;
    if (key === 'ArrowLeft') navigate(-4, 0, 0);
    else if (key === 'ArrowRight') navigate(4, 0, 0);
    else if (key === 'ArrowUp') navigate(0, 4, 0);
    else if (key === 'ArrowDown') navigate(0, -4, 0);
    else if (key === '+' || key === '=') zoomBy(0.82);
    else if (key === '-') zoomBy(1.22);
    else return;
    event.preventDefault();
  });
  el('pauseBtn').addEventListener('click', function () {
    paused = !paused;
    el('pauseBtn').textContent = paused ? '▶️ استئناف الحركة' : '⏸️ إيقاف الحركة';
  });
  el('speedSel').addEventListener('change', function () { speed = parseFloat(el('speedSel').value) || 0; });

  renderer.domElement.addEventListener('pointermove', function (event) {
    var rect = renderer.domElement.getBoundingClientRect();
    mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    var meshes = personMeshes.concat(zahleMeshes)
      .filter(function (i) { return i.mesh.visible; })
      .map(function (i) { return i.mesh; });
    var hits = raycaster.intersectObjects(meshes, false);
    var label = el('hoverLabel');
    if (hits.length) {
      var mesh = hits[0].object;
      if (hovered && hovered !== mesh) hovered.scale.setScalar(1);
      hovered = mesh; hovered.scale.setScalar(1.5);
      label.style.display = 'block';
      label.style.right = (event.clientX - rect.left + 12) + 'px';
      label.style.top = (event.clientY - rect.top + 12) + 'px';
      label.textContent = mesh.userData.name + ' — ' + mesh.userData.family + ' / ' + mesh.userData.registry;
    } else {
      if (hovered) hovered.scale.setScalar(1);
      hovered = null; label.style.display = 'none';
    }
  });
  renderer.domElement.addEventListener('pointerleave', function () {
    if (hovered) hovered.scale.setScalar(1);
    hovered = null; el('hoverLabel').style.display = 'none';
  });
  renderer.domElement.addEventListener('click', function () {
    if (!hovered) return;
    if (hovered.userData.is_zahle) {
      el('notice').textContent = 'بيانات زحلة للعرض فقط — افتح صفحة «بيانات زحلة»';
      el('notice').style.display = 'block';
      return;
    }
    var pid = hovered.userData.id;
    try { bridge.openPerson(pid); }
    catch (e) { el('notice').textContent = 'تعذّر فتح الملف: ' + e; el('notice').style.display = 'block'; }
  });
  window.addEventListener('resize', function () {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });
}

function animate() {
  requestAnimationFrame(animate);
  if (document.hidden) return;
  var now = performance.now();
  var dt = Math.min(0.05, (now - (animate.last || now)) / 1000);
  animate.last = now;

  function tween(item, apply) {
    var t = Math.max(0, Math.min(1, (now - item.revealAt) / 600));
    apply(t * t * (3 - 2 * t));
  }
  familyGroups.forEach(function (o) { tween(o, function (t) { o.group.scale.setScalar(Math.max(0.001, t)); }); });
  registryGroups.forEach(function (o) { tween(o, function (t) { o.group.scale.setScalar(Math.max(0.001, t)); }); });
  personMeshes.forEach(function (o) { tween(o, function (t) { o.mesh.scale.setScalar(Math.max(0.001, t)); }); });
  Object.keys(linesByType).forEach(function (type) {
    linesByType[type].forEach(function (line) {
      var t = Math.max(0, Math.min(1, (now - revealStart - 1500) / 700));
      line.material.opacity = line.userData.targetOpacity * t;
    });
  });

  if (!paused && speed > 0 && now - revealStart > 2200) {
    registryGroups.forEach(function (o) { o.group.rotation.y += speed * dt; });
  }
  if (relationsVisible) updateLines();
  controls.update();
  renderer.render(scene, camera);
}

function init(data) {
  DATA = data;
  cssVars(data.config.theme || {});
  revealStart = performance.now();
  scene = new THREE.Scene();
  scene.background = new THREE.Color((data.config.theme && data.config.theme.bg) || '#F1F5F9');
  camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.1, 1000);
  camera.position.set(0, 26, 46);
  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(window.innerWidth, window.innerHeight);
  el('scene').appendChild(renderer.domElement);
  controls = new THREE.OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.maxDistance = 160;
  controls.saveState();
  scene.add(new THREE.AmbientLight(0xffffff, 0.85));
  var light = new THREE.DirectionalLight(0xffffff, 0.6);
  light.position.set(20, 40, 20); scene.add(light);
  personGeometry = new THREE.SphereGeometry(0.34, 10, 8);
  mouse = new THREE.Vector2(); raycaster = new THREE.Raycaster();
  buildFamilies(); buildRelations(); buildFamilyExtras(); buildZahlePoints();
  buildControls(); setupEvents();
  el('notice').style.display = 'none';
  animate();
}

/* البيانات تُحقن من Python في window.SCENE_DATA بعد اكتمال تحميل الصفحة.
   الجسر يُستخدم فقط لاستدعاء openPerson بأمان. */
function startScene() {
  if (window._sceneStarted || !window.SCENE_DATA) return;
  window._sceneStarted = true;
  try { init(window.SCENE_DATA); }
  catch (e) {
    var message = String((e && e.message) || e);
    if (/webgl|context/i.test(message)) {
      el('notice').textContent = 'تعذّر تفعيل الرسم ثلاثي الأبعاد (WebGL) على هذا الجهاز. جرّب تحديث تعريفات الرسوم أو إعادة تشغيل البرنامج.';
    } else {
      el('notice').textContent = 'تعذّر تحميل بيانات المشهد: ' + message;
    }
  }
}
window.startScene = startScene;

try {
  new QWebChannel(qt.webChannelTransport, function (channel) {
    bridge = channel.objects.bridge;
    startScene();
  });
} catch (e) {
  startScene();
}
setTimeout(function () {
  if (!window._sceneStarted) {
    el('notice').textContent = 'تعذّر تحميل بيانات المشهد: لم تصل البيانات من البرنامج';
  }
}, 8000);
