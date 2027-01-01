three.min.js is three 0.188.0 (MIT, see THREE-LICENSE.txt), reduced to what models.js and office.js use. It is stored here so the office works offline.

To rebuild: unpack `npm pack three@0.188.0`, save the export list below as entry.js beside the package folder, and run
`esbuild entry.js --bundle --minify --format=esm --alias:three=./package/build/three.module.js --outfile=three.min.js`

    export {Scene,Color,PerspectiveCamera,WebGLRenderer,HemisphereLight,DirectionalLight,PointLight,Group,Mesh,MeshStandardMaterial,MeshBasicMaterial,BufferAttribute,PlaneGeometry,BoxGeometry,CylinderGeometry,SphereGeometry,CapsuleGeometry,TorusGeometry,LatheGeometry,SplineCurve,RingGeometry,Matrix4,Euler,Quaternion,Vector2,Vector3,Raycaster,CanvasTexture,RepeatWrapping,SRGBColorSpace,NeutralToneMapping,PCFShadowMap,DoubleSide,PMREMGenerator} from 'three'
    export {OrbitControls} from './package/examples/jsm/controls/OrbitControls.js'
    export {mergeGeometries,mergeVertices} from './package/examples/jsm/utils/BufferGeometryUtils.js'
    export {RoundedBoxGeometry} from './package/examples/jsm/geometries/RoundedBoxGeometry.js'
    export {RoomEnvironment} from './package/examples/jsm/environments/RoomEnvironment.js'
