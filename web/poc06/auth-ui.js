/** Phase 2.3 authentication UI. Password never enters localStorage or logs. */
export async function authRequest(path,{password,request=fetch}={}) {
  let response;
  try {
    response=await request(path,{
      method:password===undefined&&path.endsWith("/status")?"GET":"POST",
      credentials:"same-origin",
      cache:"no-store",
      ...(password===undefined?{}:{headers:{"Content-Type":"application/json"},body:JSON.stringify({password})}),
    });
  } catch {
    throw new Error("Local sign-in service is unavailable.");
  }
  if (!response?.ok) {
    if(response?.status===401) throw new Error("Incorrect password or temporarily locked. Try again later.");
    throw new Error("Unable to complete sign-in. Use the local Phase 2 server.");
  }
  try {return await response.json();}
  catch {throw new Error("Unable to verify sign-in.");}
}

export const sessionStatus=(request=fetch)=>authRequest("/api/v1/auth/status",{request});
export const signIn=(password,request=fetch)=>authRequest("/api/v1/auth/login",{password,request});
export const signOut=(request=fetch)=>authRequest("/api/v1/auth/logout",{request});

export function initializeAuth({onChange}) {
  const $=id=>document.getElementById(id);
  const form=$("login-form"),password=$("login-password");
  const message=$("auth-status"),logout=$("auth-logout");
  let authenticated=false;
  function apply(value,text) {
    authenticated=value;
    password.value="";
    logout.disabled=!value;
    form.hidden=value;
    message.textContent=text;
    onChange(value);
  }
  form.addEventListener("submit",async(event)=>{
    event.preventDefault();
    const value=password.value;
    password.value="";
    const button=$("auth-login");
    button.disabled=true;
    try {
      const result=await signIn(value);
      apply(result.authenticated===true,"Signed in to local alert storage.");
    } catch(error) {
      apply(false,error.message);
    } finally {button.disabled=false;}
  });
  logout.addEventListener("click",async()=>{
    logout.disabled=true;
    try {
      await signOut();
      apply(false,"Signed out. Local saving is disabled.");
    } catch(error) {
      // Fail closed on uncertain session status: no new saved writes.
      apply(false,"Session could not be verified. Reload before signing in.");
    }
  });
  void sessionStatus().then(result=>{
    apply(result.authenticated===true,result.authenticated?"Local session restored.":"Sign in to use local saved history.");
  }).catch(()=>apply(false,"Sign-in requires the Phase 2 localhost server."));
}
