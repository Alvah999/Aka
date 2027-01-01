three.min.js is three 0.188.0 (MIT, see THREE-LICENSE.txt), reduced to what office.js uses. It is stored here so the office works offline.

To rebuild: unpack `npm pack three@0.188.0`, save the export list below as entry.js beside the package folder, and run
`esbuild entry.js --bundle --minify --format=esm --alias:three=./package/build/three.module.js --outfile=three.min.js`

    export {Scene,Color,PerspectiveCamera,WebGLRenderer,HemisphereLight,DirectionalLight,Group,Mesh,MeshLambertMaterial,MeshBasicMaterial,PlaneGeometry,BoxGeometry,CylinderGeometry,SphereGeometry,CapsuleGeometry,TorusGeometry,CircleGeometry,RingGeometry,Float32BufferAttribute,Matrix4,Euler,Quaternion,Vector2,Vector3,Raycaster,CanvasTexture,SRGBColorSpace,PCFShadowMap,DoubleSide} from 'three'
    export {OrbitControls} from './package/examples/jsm/controls/OrbitControls.js'
    export {mergeGeometries} from './package/examples/jsm/utils/BufferGeometryUtils.js'
    export {RoundedBoxGeometry} from './package/examples/jsm/geometries/RoundedBoxGeometry.js'
