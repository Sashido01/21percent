// Pure helpers: usable in the tool-call JavaScript environment without Node,
// network, browser APIs or Web Crypto. Never print the transport contents.
const CHUNK_CHARS = 1024;
const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function decode64(s, size) {
  if (!Number.isSafeInteger(size) || size <= 0 ||
      s.length !== 4 * Math.ceil(size / 3)) throw Error("Base64 length mismatch");
  const out = new Uint8Array(size);
  const pad = (3 - size % 3) % 3;
  let p = 0;
  for (let i = 0; i < s.length; i += 4) {
    const last = i + 4 === s.length;
    const a = alphabet.indexOf(s[i]), b = alphabet.indexOf(s[i+1]);
    const c = last && pad === 2 ? 0 : alphabet.indexOf(s[i+2]);
    const d = last && pad !== 0 ? 0 : alphabet.indexOf(s[i+3]);
    if (a < 0 || b < 0 || c < 0 || d < 0 ||
        (last && pad === 2 && (s[i+2] !== "=" || (b & 15))) ||
        (last && pad !== 0 && s[i+3] !== "=") ||
        (last && pad === 1 && (c & 3))) throw Error("Invalid canonical base64");
    const x = (a << 18) | (b << 12) | (c << 6) | d;
    if (p < size) out[p++] = x >>> 16;
    if (p < size) out[p++] = x >>> 8;
    if (p < size) out[p++] = x;
  }
  return out;
}

function sha256(bytes) {
  const K = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  const h = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const buf = new Uint8Array(Math.ceil((bytes.length+9)/64)*64);
  buf.set(bytes); buf[bytes.length] = 128;
  const view = new DataView(buf.buffer);
  view.setUint32(buf.length-8, Math.floor(bytes.length/0x20000000));
  view.setUint32(buf.length-4, (bytes.length*8)>>>0);
  const ro = (x,n)=>(x>>>n)|(x<<(32-n)), w = new Uint32Array(64);
  for (let o=0;o<buf.length;o+=64) {
    for(let i=0;i<16;i++) w[i]=view.getUint32(o+i*4);
    for(let i=16;i<64;i++){
      const a=w[i-15],b=w[i-2];
      w[i]=(w[i-16]+(ro(a,7)^ro(a,18)^(a>>>3))+w[i-7]+(ro(b,17)^ro(b,19)^(b>>>10)))>>>0;
    }
    let [a,b,c,d,e,f,g,j]=h;
    for(let i=0;i<64;i++){
      const t1=(j+(ro(e,6)^ro(e,11)^ro(e,25))+((e&f)^(~e&g))+K[i]+w[i])>>>0;
      const t2=((ro(a,2)^ro(a,13)^ro(a,22))+((a&b)^(a&c)^(b&c)))>>>0;
      j=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;
    }
    const block=[a,b,c,d,e,f,g,j];
    for(let i=0;i<8;i++) h[i]=(h[i]+block[i])>>>0;
  }
  return h.map(x=>x.toString(16).padStart(8,"0")).join("");
}

async function uploadTransport({read, createBlob}, {repository, ref, expected}) {
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repository) ||
      typeof ref !== "string" || !ref ||
      !Number.isSafeInteger(expected.size) || expected.size <= 0 ||
      !/^[a-f0-9]{64}$/.test(expected.sha256) ||
      !/^[a-f0-9]{40}$/.test(expected.git_blob) ||
      expected.chunk_chars !== CHUNK_CHARS) throw Error("Invalid expected metadata");
  if (sha256(new Uint8Array([97,98,99])) !== "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    throw Error("SHA-256 self-test");
  const encodedLength = 4*Math.ceil(expected.size/3);
  const total = Math.ceil(encodedLength/CHUNK_CHARS);
  if (expected.chunks !== total) throw Error("Expected chunk count mismatch");
  const chunks = [];
  // Batch up to five disjoint, bounded ranges, matching the file reader contract.
  for (let start=1;start<=total;) {
    const requests=[];
    for (let i=0;i<5 && start<=total;i++) {
      const n=Math.min(50,total-start+1);
      requests.push({ref_id:ref,mode:"full",start_line:start,max_lines:n});
      start+=n;
    }
    const result=await read({read:requests});
    if (result.warnings?.length || result.results?.length!==requests.length)
      throw Error("Missing file reader result");
    for (let i=0;i<requests.length;i++){
      const req=requests[i], x=result.results[i];
      if (x.warnings?.length || x.start_line!==req.start_line ||
          x.end_line!==req.start_line+req.max_lines-1 || x.total_lines!==total ||
          !Array.isArray(x.content) || x.content.some(p=>typeof p!=="string"))
        throw Error("Truncated or unexpected transport range");
      const lines=x.content.join("\n").split("\n").filter(l=>l.length);
      if (lines.length!==req.max_lines) throw Error("Missing transport lines");
      for (const line of lines) {
        const m=/^CHUNK (\d+) ([A-Za-z0-9+/=]+)$/.exec(line);
        const length=Math.min(CHUNK_CHARS,encodedLength-chunks.length*CHUNK_CHARS);
        if (!m || m[1]!==String(chunks.length).padStart(4,"0") ||
            m[2].length!==length) throw Error("Missing or invalid chunk");
        chunks.push(m[2]);
      }
    }
  }
  const b64=chunks.join(""), bytes=decode64(b64,expected.size);
  const digest=sha256(bytes);
  if (chunks.length!==total || digest!==expected.sha256) throw Error("Transport digest mismatch");
  const response=await createBlob({repository_full_name:repository,encoding:"base64",content:b64});
  if (response.result?.sha!==expected.git_blob) throw Error("Git blob mismatch");
  return {status:"PASS",chunks:total,bytes:bytes.length,sha256:digest,git_blob:response.result.sha};
}

export {decode64,sha256,uploadTransport};
