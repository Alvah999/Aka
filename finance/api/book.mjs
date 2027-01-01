import {get,put,BlobPreconditionFailedError} from '@vercel/blob'
import {serve} from './_sync.mjs'
const NAME='owner-book.json'
const store={
 async read(){const r=await get(NAME,{access:'private',useCache:false});return r?.stream?{etag:r.blob.etag,text:await new Response(r.stream).text()}:null},
 async write(text,etag){
  try{return (await put(NAME,text,{access:'private',contentType:'application/json',cacheControlMaxAge:60,...(etag?{allowOverwrite:true,ifMatch:etag}:{})})).etag}
  catch(e){if(e instanceof BlobPreconditionFailedError||((await this.read())?.etag||'')!==etag)return null;throw e}
 }
}
export default {fetch:serve(store)}
