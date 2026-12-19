/* خريطة العائلات والعلاقات ثلاثية الأبعاد —Three.js r128 */
var bridge, DATA, scene, camera, renderer, controls, raycaster, mouse;
var familyGroups = [], registryGroups = [], personMeshes = [], linesByType = {};
var paused = false, speed = 0.15, revealStart = 0, relationsVisible = true;
var hovered = null, personGeometry = null, personMaterials = {};

function el(id) { return document.getElementById(id); }

function cssVars(theme) {
  var root = document.documentElement;
  root.style.setProperty('--panel', theme.panel || '#FFFFFF');
  root.style.setProperty('--text', theme.text || '#1E2A3A');
  root.style.setProperty('--border', theme.border || '#CBD5E1');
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

function buildFamilies() {
  var families = DATA.families || [];
  var count = Math.max(1, families.length);
  var radius = Math.max(20, count * 4.6);
  families.forEach(function (fam, fi) {
    var angle = (fi / count) * Math.PI * 2;
    var group = new THREE.Group();
    group.position.set(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
    scene.add(group);
    group.add(labelSprite(fam.name, 2.2));
    group.scale.setScalar(0.001);
    familyGroups.push({ group: group, revealAt: 150 + fi * 90 });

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
    makeLine(a, b, rel.type, false);
  });
  // مفتاح «له نفوذ عليه» محجوز بلا بيانات: لا تُرسم خطوط قبل توفرها.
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

function buildControls() {
  var region = el('regionFilter');
  (DATA.regions || []).forEach(function (r) {
    var opt = document.createElement('option'); opt.value = r; opt.textContent = r; region.appendChild(opt);
  });
  var toggles = el('relationToggles');
  Object.keys(linesByType).forEach(function (type) {
    var label = document.createElement('label');
    var box = document.createElement('input'); box.type = 'checkbox'; box.checked = true;
    box.dataset.type = type;
    box.addEventListener('change', function () {
      linesByType[type].forEach(function (line) { line.visible = box.checked; });
    });
    label.appendChild(box);
    label.appendChild(document.createTextNode(DATA.relation_labels[type] || type));
    toggles.appendChild(label);
  });
  var influence = document.createElement('label');
  var ib = document.createElement('input'); ib.type = 'checkbox';
  influence.appendChild(ib);
  influence.appendChild(document.createTextNode('له نفوذ عليه (لا توجد بيانات)'));
  toggles.appendChild(influence);

  var legend = el('legend');
  var html = '<h4>مفتاح الألوان</h4>';
  Object.keys(DATA.status_labels || {}).forEach(function (key) {
    var c = (DATA.config.person_colors && DATA.config.person_colors[key]) || '#10B981';
    html += '<div class="legend-item"><span class="dot" style="background:' + c + '"></span>' + DATA.status_labels[key] + '</div>';
  });
  Object.keys(linesByType).forEach(function (type) {
    var c = (DATA.config.relation_colors && DATA.config.relation_colors[type]) || '#F59E0B';
    html += '<div class="legend-item"><span class="line" style="border-color:' + c + '"></span>' + (DATA.relation_labels[type] || type) + '</div>';
  });
  html += '<div class="legend-item"><span class="line dashed" style="border-color:#8B5CF6"></span>له نفوذ عليه</div>';
  legend.innerHTML = html;
  el('stats').textContent = 'العائلات: ' + DATA.stats.families + ' | الأشخاص: ' + DATA.stats.people + ' | العلاقات: ' + DATA.stats.relationships;
}

function applyFilters(focus) {
  var pn = el('searchPerson').value.trim();
  var fn = el('searchFamily').value.trim();
  var rn = el('searchReg').value.trim();
  var region = el('regionFilter').value;
  var first = null;
  personMeshes.forEach(function (item) {
    var u = item.mesh.userData;
    var ok = (!pn || u.name.indexOf(pn) >= 0) &&
             (!fn || u.family.indexOf(fn) >= 0) &&
             (!rn || String(u.registry).indexOf(rn) >= 0) &&
             (!region || u.region === region);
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

function setupEvents() {
  ['searchPerson', 'searchFamily', 'searchReg', 'regionFilter'].forEach(function (id) {
    el(id).addEventListener('input', function () { applyFilters(true); });
    el(id).addEventListener('change', function () { applyFilters(true); });
  });
  el('resetBtn').addEventListener('click', function () {
    ['searchPerson', 'searchFamily', 'searchReg', 'regionFilter'].forEach(function (id) { el(id).value = ''; });
    applyFilters(false); controls.reset();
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
    var meshes = personMeshes.filter(function (i) { return i.mesh.visible; }).map(function (i) { return i.mesh; });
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
  buildFamilies(); buildRelations(); buildControls(); setupEvents();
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
