import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Html, OrbitControls, Sparkles } from "@react-three/drei";
import { useRef } from "react";
import * as THREE from "three";
import "./CyberquenceHero3D.css";

function ShieldCore() {
  const group = useRef<THREE.Group>(null);
  const ring = useRef<THREE.Mesh>(null);
  useFrame((state, delta) => {
    if (group.current) {
      group.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.35) * 0.22;
      group.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.25) * 0.08;
    }
    if (ring.current) ring.current.rotation.z += delta * 0.18;
  });

  const shieldShape = new THREE.Shape();
  shieldShape.moveTo(0, 1.45);
  shieldShape.quadraticCurveTo(0.75, 1.15, 1.05, 0.95);
  shieldShape.lineTo(0.92, -0.15);
  shieldShape.quadraticCurveTo(0.7, -1.0, 0, -1.45);
  shieldShape.quadraticCurveTo(-0.7, -1.0, -0.92, -0.15);
  shieldShape.lineTo(-1.05, 0.95);
  shieldShape.quadraticCurveTo(-0.75, 1.15, 0, 1.45);

  return (
    <group ref={group}>
      <mesh>
        <extrudeGeometry args={[shieldShape, { depth: 0.18, bevelEnabled: true, bevelSegments: 3, steps: 1, bevelSize: 0.08, bevelThickness: 0.08 }]} />
        <meshPhysicalMaterial color="#087dcb" emissive="#006bff" emissiveIntensity={0.65} metalness={0.65} roughness={0.2} transparent opacity={0.82} />
      </mesh>
      <mesh position={[0, 0, 0.19]} scale={0.73}>
        <icosahedronGeometry args={[1, 2]} />
        <meshStandardMaterial color="#26d9ff" emissive="#078cff" emissiveIntensity={1.8} wireframe />
      </mesh>
      <mesh position={[0, 0, 0.42]}>
        <sphereGeometry args={[0.42, 24, 24]} />
        <meshPhysicalMaterial color="#65eaff" emissive="#00aaff" emissiveIntensity={1.5} roughness={0.18} metalness={0.2} />
      </mesh>
      {Array.from({ length: 12 }).map((_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return <mesh key={i} position={[Math.cos(a) * 0.62, Math.sin(a) * 0.62, 0.48]}>
          <sphereGeometry args={[0.045, 10, 10]} />
          <meshBasicMaterial color="#b9f8ff" />
        </mesh>;
      })}
      <mesh ref={ring} rotation={[0.7, 0.2, 0]} scale={[1.35, 1.35, 0.18]}>
        <torusGeometry args={[1, 0.012, 8, 100]} />
        <meshBasicMaterial color="#39dfff" />
      </mesh>
      <mesh rotation={[1.1, 0.5, 0.5]} scale={[1.55, 1.55, 0.2]}>
        <torusGeometry args={[1, 0.008, 8, 100]} />
        <meshBasicMaterial color="#8b75ff" />
      </mesh>
    </group>
  );
}

function MiniRobot() {
  const bot = useRef<THREE.Group>(null);
  useFrame((state) => {
    if (bot.current) bot.current.position.y = 0.1 + Math.sin(state.clock.elapsedTime * 1.4) * 0.08;
  });
  return <group ref={bot} position={[2.05, -0.75, 0.1]} scale={0.52}>
    <mesh>
      <boxGeometry args={[0.9, 0.72, 0.62]} />
      <meshPhysicalMaterial color="#162d58" metalness={0.8} roughness={0.2} />
    </mesh>
    <mesh position={[0, 0, 0.34]}>
      <boxGeometry args={[0.62, 0.27, 0.08]} />
      <meshBasicMaterial color="#25dcff" />
    </mesh>
    {[-0.18, 0.18].map((x) => <mesh key={x} position={[x, 0, 0.4]}>
      <sphereGeometry args={[0.055, 12, 12]} />
      <meshBasicMaterial color="#ffffff" />
    </mesh>)}
    <mesh position={[0, 0.52, 0]}>
      <cylinderGeometry args={[0.025, 0.025, 0.35, 8]} />
      <meshStandardMaterial color="#43dfff" emissive="#00aaff" emissiveIntensity={1} />
    </mesh>
    <mesh position={[0, 0.7, 0]}>
      <sphereGeometry args={[0.09, 12, 12]} />
      <meshBasicMaterial color="#5ceaff" />
    </mesh>
  </group>;
}

function HoloPanel({ position, title, value }: { position: [number, number, number]; title: string; value: string }) {
  return <Html position={position} transform distanceFactor={5} center>
    <div className="cyber-holo-panel">
      <span>{title}</span>
      <strong>{value}</strong>
      <i />
    </div>
  </Html>;
}

function Scene() {
  return <>
    <ambientLight intensity={0.8} />
    <pointLight position={[4, 4, 5]} intensity={70} color="#00bfff" />
    <pointLight position={[-4, -2, 3]} intensity={45} color="#7657ff" />
    <Float speed={1.2} rotationIntensity={0.12} floatIntensity={0.22}>
      <ShieldCore />
    </Float>
    <MiniRobot />
    <HoloPanel position={[-2.1, 1.15, 0.25]} title="URL SCAN" value="ACTIVE" />
    <HoloPanel position={[2.0, 1.05, -0.3]} title="AI ENGINE" value="ONLINE" />
    <Sparkles count={65} scale={5.5} size={2.2} speed={0.35} color="#63ddff" />
    <OrbitControls enablePan={false} enableZoom={false} autoRotate autoRotateSpeed={0.45} />
  </>;
}

export default function CyberquenceHero3D() {
  return <section className="cyberquence-hero">
    <div className="cyberquence-copy">
      <div className="cyberquence-eyebrow"><span /> NEXT-GENERATION DIGITAL SAFETY</div>
      <h1>See the scam <em>chain</em>,<br />not just the message.</h1>
      <p>CYBERQUENCE AI analyses suspicious URLs, messages and screenshots, connects related threat signals, and explains safer next steps.</p>
      <div className="cyberquence-actions">
        <a className="cyberquence-primary" href="/register">Create free account <span>↗</span></a>
        <a className="cyberquence-secondary" href="#modules">Explore the platform</a>
      </div>
      <div className="cyberquence-trust"><span>✓ Explainable analysis</span><span>✓ Multi-modal scanning</span><span>✓ User-controlled uploads</span></div>
    </div>
    <div className="cyberquence-visual" aria-label="Animated 3D AI cybersecurity shield, robot and command center">
      <Canvas camera={{ position: [0, 0, 7], fov: 42 }} dpr={[1, 1.35]} gl={{ antialias: false, alpha: true }}>
        <Scene />
      </Canvas>
      <div className="cyberquence-visual-caption"><span className="live-dot" /> THREAT INTELLIGENCE CORE <b>● ONLINE</b></div>
    </div>
  </section>;
}
