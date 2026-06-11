import React, { useRef, useMemo, useEffect, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';

// TalentNetwork: A stable Vanta Net inspired network
function TalentNetwork() {
  const { viewport, pointer } = useThree();
  const groupRef = useRef();
  const linesRef = useRef();

  // 1. Generate persistent, stable node layout deterministically
  const nodes = useMemo(() => {
    const list = [];
    
    // Core hub at center
    list.push({
      id: 'core',
      basePos: new THREE.Vector3(0, 0, 0),
      pos: new THREE.Vector3(0, 0, 0),
      size: 0.065,
      color: '#ffffff'
    });

    // 4 major cluster hubs
    const hubPositions = [
      new THREE.Vector3(-2.2, 0.8, -0.5),
      new THREE.Vector3(2.2, 0.8, -0.5),
      new THREE.Vector3(-1.8, -1.2, -0.3),
      new THREE.Vector3(1.8, -1.2, -0.3)
    ];
    const hubColors = ['#60a5fa', '#8b5cf6', '#3b82f6', '#4f46e5'];

    hubPositions.forEach((hp, i) => {
      list.push({
        id: `hub-${i}`,
        basePos: hp.clone(),
        pos: hp.clone(),
        size: 0.04,
        color: hubColors[i]
      });
    });

    // 30 supporting candidate nodes clustered around core and hubs
    // Using pseudo-random math for consistent placement
    for (let i = 0; i < 30; i++) {
      const angle = (i / 30) * Math.PI * 2 + (i % 3) * 0.4;
      const radius = 1.0 + (i % 4) * 0.45;
      const x = Math.cos(angle) * radius + (i % 2 === 0 ? 0.3 : -0.3);
      const y = Math.sin(angle) * radius * 0.7 + (i % 3 === 0 ? 0.2 : -0.2);
      const z = (i % 5) * 0.25 - 0.6; // subtle depth

      list.push({
        id: `node-${i}`,
        basePos: new THREE.Vector3(x, y, z),
        pos: new THREE.Vector3(x, y, z),
        size: 0.02,
        color: '#475569' // Slate grey
      });
    }

    return list;
  }, []);

  // Mesh reference lookup to update positions imperatively
  const meshRefs = useRef([]);

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // 2. Slow, stable wave drift (coherent grid distortion)
    nodes.forEach((n, idx) => {
      const waveX = Math.sin(time * 0.12 + n.basePos.y * 0.8) * 0.08;
      const waveY = Math.cos(time * 0.10 + n.basePos.x * 0.8) * 0.08;
      const waveZ = Math.sin(time * 0.15 + n.basePos.z * 0.6) * 0.05;

      n.pos.copy(n.basePos).add(new THREE.Vector3(waveX, waveY, waveZ));

      if (meshRefs.current[idx]) {
        meshRefs.current[idx].position.copy(n.pos);
      }
    });

    // 3. Smooth collective tilt of the group in response to mouse
    if (groupRef.current) {
      const targetRotY = pointer.x * 0.14;
      const targetRotX = -pointer.y * 0.14;
      groupRef.current.rotation.y = THREE.MathUtils.lerp(groupRef.current.rotation.y, targetRotY, 0.05);
      groupRef.current.rotation.x = THREE.MathUtils.lerp(groupRef.current.rotation.x, targetRotX, 0.05);
    }

    // 4. Proximity-Based Connection Lines (Vanta Net inspired)
    const linePositions = [];
    const lineColors = [];
    const maxDistance = 1.35;

    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const n1 = nodes[i];
        const n2 = nodes[j];

        const dist = n1.pos.distanceTo(n2.pos);
        if (dist < maxDistance) {
          // Opacity fades smoothly to 0 at max distance (eliminates flicker)
          const strength = 1.0 - (dist / maxDistance);
          const brightness = strength * 0.16; // subtle graphite glow

          linePositions.push(n1.pos.x, n1.pos.y, n1.pos.z);
          linePositions.push(n2.pos.x, n2.pos.y, n2.pos.z);

          // Graphite connection line colors
          const baseColor = new THREE.Color('#334155');
          lineColors.push(baseColor.r * brightness, baseColor.g * brightness, baseColor.b * brightness);
          lineColors.push(baseColor.r * brightness, baseColor.g * brightness, baseColor.b * brightness);
        }
      }
    }

    if (linesRef.current) {
      const geometry = linesRef.current.geometry;
      geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(linePositions), 3));
      geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(lineColors), 3));
      geometry.computeBoundingSphere();
      geometry.setDrawRange(0, linePositions.length / 3);
    }
  });

  return (
    <group ref={groupRef}>
      {/* Network Connection Lines */}
      <lineSegments ref={linesRef}>
        <bufferGeometry />
        <lineBasicMaterial 
          vertexColors={true} 
          transparent={true} 
          opacity={0.8} 
          depthWrite={false} 
          blending={THREE.AdditiveBlending}
        />
      </lineSegments>

      {/* Nodes rendering */}
      {nodes.map((node, idx) => (
        <mesh 
          key={node.id} 
          position={node.pos} 
          ref={el => meshRefs.current[idx] = el}
        >
          <sphereGeometry args={[node.size, 16, 16]} />
          <meshBasicMaterial 
            color={node.color} 
            transparent 
            opacity={node.id === 'core' ? 1 : 0.4} 
          />
        </mesh>
      ))}
    </group>
  );
}

export default function ConstellationCanvas() {
  const [webglSupported, setWebglSupported] = useState(true);

  useEffect(() => {
    try {
      const canvas = document.createElement('canvas');
      const supported = !!(window.WebGLRenderingContext && (canvas.getContext('webgl') || canvas.getContext('experimental-webgl')));
      setWebglSupported(supported);
    } catch {
      setWebglSupported(false);
    }
  }, []);

  if (!webglSupported) {
    return (
      <div 
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          width: '100vw',
          height: '100vh',
          background: 'radial-gradient(circle at 50% 50%, #030305 0%, #050507 100%)',
          zIndex: -1
        }}
      />
    );
  }

  return (
    <div style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', zIndex: 0, pointerEvents: 'none' }}>
      <Canvas
        camera={{ position: [0, 0, 4.4], fov: 60 }}
        style={{ background: '#020204' }}
        gl={{ antialias: true, alpha: false }}
      >
        <ambientLight intensity={0.8} />
        <TalentNetwork />
      </Canvas>
    </div>
  );
}
