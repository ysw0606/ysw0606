import streamlit as st
import streamlit.components.v1 as components

# 페이지 설정
st.set_page_config(page_title="Sky Park | Stable Edition", layout="wide")

# 사이드바 (최소한의 가이드)
with st.sidebar:
    st.title("SKY PARK SYSTEM")
    st.caption("Ver 2.1 - Stability Fix")
    st.write("- **ESC**: 설정 및 일시정지")
    st.write("- **WASD**: 이동")
    st.write("- **CLICK**: 사격")
    if st.button("강제 재시작 (Restart)"):
        st.rerun()

# 게임 엔진 및 UI 통합
game_html = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; overflow: hidden; background: #050505; font-family: 'Oswald', sans-serif; }
        
        /* 메인 화면 - 이미지 로드 실패 대비 배경색 지정 */
        #startScreen {
            position: absolute; top: 0; left: 0; width: 100%; height: 100%;
            background: #1a1a1a; /* 기본 배경색 */
            background-image: linear-gradient(rgba(0,0,0,0.6), rgba(0,0,0,0.9));
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            z-index: 200; color: white; transition: opacity 0.5s ease;
        }
        #titleLogo {
            font-size: clamp(4rem, 10vw, 8rem); font-weight: 900; letter-spacing: -2px;
            text-shadow: 0 0 20px rgba(255, 204, 0, 0.5); margin-bottom: 20px;
            color: #ffcc00; text-align: center;
        }
        .btn-start {
            padding: 15px 60px; font-size: 1.8rem; background: #ffcc00; color: #000;
            border: none; cursor: pointer; font-weight: bold; border-radius: 4px;
            transition: 0.2s;
        }
        .btn-start:hover { transform: scale(1.05); background: #fff; }

        /* 인게임 HUD */
        #hud {
            position: absolute; bottom: 30px; left: 30px; color: #fff;
            z-index: 10; display: none; pointer-events: none;
        }
        .stat-box { font-size: 1.2rem; letter-spacing: 1px; text-shadow: 2px 2px 4px #000; }
        
        /* 설정/일시정지 메뉴 */
        #settingsMenu {
            position: absolute; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0, 0, 0, 0.8); display: none;
            flex-direction: column; align-items: center; justify-content: center;
            z-index: 150; backdrop-filter: blur(8px);
        }
        .menu-card {
            background: #111; padding: 40px; border-radius: 8px; border-top: 4px solid #ffcc00;
            width: 280px; text-align: center; color: white;
        }
        .setting-row { margin: 20px 0; text-align: left; }
        label { display: block; color: #888; font-size: 0.8rem; margin-bottom: 8px; }
        input[type=range] { width: 100%; accent-color: #ffcc00; cursor: pointer; }
        .btn-resume {
            width: 100%; padding: 12px; background: #ffcc00; color: #000;
            border: none; font-weight: bold; cursor: pointer; margin-top: 15px;
        }

        /* 크로스헤어 */
        #crosshair {
            position: absolute; top: 50%; left: 50%; width: 14px; height: 14px;
            border: 2px solid rgba(0,255,0,0.8); border-radius: 50%;
            transform: translate(-50%, -50%); pointer-events: none; z-index: 50; display: none;
        }
    </style>
    <link href="https://fonts.googleapis.com/css2?family=Oswald:wght@700&display=swap" rel="stylesheet">
</head>
<body>
    <div id="startScreen">
        <div id="titleLogo">SKY PARK</div>
        <button class="btn-start" id="playBtn">READY TO PLAY</button>
        <p style="margin-top: 20px; opacity: 0.6; font-size: 0.9rem;">CLICK START TO ENTER BATTLEFIELD</p>
    </div>

    <div id="settingsMenu">
        <div class="menu-card">
            <h2 style="margin-top:0">PAUSED</h2>
            <div class="setting-row">
                <label>SENSITIVITY</label>
                <input type="range" id="sens" min="0.1" max="2.0" step="0.1" value="1.0">
            </div>
            <div class="setting-row">
                <label>FOV</label>
                <input type="range" id="fov" min="60" max="100" step="1" value="75">
            </div>
            <button class="btn-resume" id="resumeBtn">RESUME</button>
        </div>
    </div>

    <div id="crosshair"></div>
    <div id="hud">
        <div class="stat-box">ROUND <span id="round">1</span>/5</div>
        <div class="stat-box">KILLS: <span id="kills">0</span></div>
    </div>

    <script type="importmap">
        {
            "imports": {
                "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
                "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
            }
        }
    </script>

    <script type="module">
        import * as THREE from 'three';
        import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';

        let scene, camera, renderer, controls, gun;
        let isStarted = false;
        let isPaused = false;
        let currentRound = 1;
        let killsInRound = 0;
        let requiredKills = 3;
        const targets = [];
        const move = { fwd: false, bwd: false, left: false, right: false };
        const velocity = new THREE.Vector3();
        const direction = new THREE.Vector3();
        let recoilY = 0;

        // 초기화 함수 실행
        init();
        animate();

        function init() {
            scene = new THREE.Scene();
            scene.background = new THREE.Color(0x0a0c10);
            scene.fog = new THREE.FogExp2(0x0a0c10, 0.03);

            camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
            camera.position.y = 1.6;

            const sunLight = new THREE.DirectionalLight(0xffffff, 1.5);
            sunLight.position.set(10, 20, 10);
            scene.add(sunLight);
            scene.add(new THREE.AmbientLight(0xffffff, 0.5));

            const floor = new THREE.Mesh(
                new THREE.PlaneGeometry(500, 500),
                new THREE.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.2, metalness: 0.5 })
            );
            floor.rotation.x = -Math.PI / 2;
            scene.add(floor);

            // 총기 모델링
            gun = new THREE.Group();
            const gBody = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.15, 0.6), new THREE.MeshStandardMaterial({color: 0x111111}));
            const gBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.7), new THREE.MeshStandardMaterial({color: 0x000000}));
            gBarrel.rotation.x = Math.PI / 2; gBarrel.position.z = -0.4;
            gun.add(gBody, gBarrel);
            gun.position.set(0.3, -0.25, -0.5);
            camera.add(gun);
            scene.add(camera);

            renderer = new THREE.WebGLRenderer({ antialias: true });
            renderer.setSize(window.innerWidth, window.innerHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            document.body.appendChild(renderer.domElement);

            controls = new PointerLockControls(camera, document.body);

            // 포인터 락 상태 감지
            controls.addEventListener('lock', () => {
                isPaused = false;
                document.getElementById('settingsMenu').style.display = 'none';
            });
            controls.addEventListener('unlock', () => {
                if (isStarted) {
                    isPaused = true;
                    document.getElementById('settingsMenu').style.display = 'flex';
                }
            });

            // 플레이 버튼 클릭 시
            document.getElementById('playBtn').addEventListener('click', () => {
                isStarted = true;
                const ss = document.getElementById('startScreen');
                ss.style.opacity = '0';
                setTimeout(() => {
                    ss.style.display = 'none';
                    document.getElementById('crosshair').style.display = 'block';
                    document.getElementById('hud').style.display = 'block';
                    controls.lock();
                    startRound();
                }, 500);
            });

            document.getElementById('resumeBtn').addEventListener('click', () => controls.lock());

            // 사격 이벤트
            document.addEventListener('mousedown', () => {
                if (isStarted && !isPaused && controls.isLocked) {
                    shoot();
                }
            });

            // 이동 조작
            const onKeyDown = (e) => {
                if(e.code === 'KeyW') move.fwd = true;
                if(e.code === 'KeyS') move.bwd = true;
                if(e.code === 'KeyA') move.left = true;
                if(e.code === 'KeyD') move.right = true;
            };
            const onKeyUp = (e) => {
                if(e.code === 'KeyW') move.fwd = false;
                if(e.code === 'KeyS') move.bwd = false;
                if(e.code === 'KeyA') move.left = false;
                if(e.code === 'KeyD') move.right = false;
            };
            document.addEventListener('keydown', onKeyDown);
            document.addEventListener('keyup', onKeyUp);

            // 설정값 변경
            document.getElementById('sens').addEventListener('input', (e) => controls.pointerSpeed = parseFloat(e.target.value));
            document.getElementById('fov').addEventListener('input', (e) => {
                camera.fov = parseInt(e.target.value);
                camera.updateProjectionMatrix();
            });

            // 윈도우 리사이즈 대응
            window.addEventListener('resize', () => {
                camera.aspect = window.innerWidth / window.innerHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(window.innerWidth, window.innerHeight);
            });
        }

        function shoot() {
            recoilY += 0.05;
            gun.position.z += 0.05;
            setTimeout(() => gun.position.z -= 0.05, 50);

            // 간단한 사운드 효과
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const g = ctx.createGain();
            osc.type = 'sawtooth';
            osc.frequency.setValueAtTime(150, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.1);
            g.gain.setValueAtTime(0.1, ctx.currentTime);
            osc.connect(g); g.connect(ctx.destination);
            osc.start(); osc.stop(ctx.currentTime + 0.1);

            const raycaster = new THREE.Raycaster();
            raycaster.setFromCamera(new THREE.Vector2(0, 0), camera);
            const intersects = raycaster.intersectObjects(targets);

            if (intersects.length > 0) {
                const hit = intersects[0].object;
                scene.remove(hit);
                targets.splice(targets.indexOf(hit), 1);
                killsInRound++;
                document.getElementById('kills').innerText = killsInRound;
                if (killsInRound >= requiredKills) nextRound();
            }
        }

        function createTarget() {
            const t = new THREE.Mesh(
                new THREE.BoxGeometry(1, 2, 1),
                new THREE.MeshStandardMaterial({ color: 0xff4400, emissive: 0xff0000, emissiveIntensity: 0.5 })
            );
            t.position.set(Math.random()*60-30, 1, Math.random()*60-30);
            scene.add(t);
            targets.push(t);
        }

        function startRound() {
            requiredKills = currentRound * 3;
            killsInRound = 0;
            document.getElementById('round').innerText = currentRound;
            document.getElementById('kills').innerText = '0';
            targets.forEach(t => scene.remove(t));
            targets.length = 0;
            for(let i=0; i<requiredKills; i++) createTarget();
        }

        function nextRound() {
            if (currentRound < 5) { currentRound++; startRound(); }
            else { alert("CHICKEN DINNER!"); location.reload(); }
        }

        function animate() {
            requestAnimationFrame(animate);
            if (!isPaused && controls.isLocked) {
                if (recoilY > 0) {
                    camera.rotation.x += recoilY;
                    recoilY *= 0.85; 
                }
                const delta = 0.1;
                velocity.x -= velocity.x * 10.0 * delta;
                velocity.z -= velocity.z * 10.0 * delta;
                direction.z = Number(move.fwd) - Number(move.bwd);
                direction.x = Number(move.right) - Number(move.left);
                direction.normalize();
                if (move.fwd || move.bwd) velocity.z -= direction.z * 400.0 * delta;
                if (move.left || move.right) velocity.x -= direction.x * 400.0 * delta;
                controls.moveRight(-velocity.x * delta);
                controls.moveForward(-velocity.z * delta);
            }
            renderer.render(scene, camera);
        }
    </script>
</body>
</html>
"""

components.html(game_html, height=800)
