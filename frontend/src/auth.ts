import { UserManager, WebStorageStateStore } from 'oidc-client-ts';
export const localAuth = import.meta.env.DEV && import.meta.env.VITE_LOCAL_AUTH === 'true';
const authority = import.meta.env.VITE_COGNITO_AUTHORITY;
const clientId = import.meta.env.VITE_COGNITO_CLIENT_ID;
export const auth = authority && clientId ? new UserManager({
  authority, client_id: clientId, redirect_uri: window.location.origin + '/',
  post_logout_redirect_uri: window.location.origin + '/', response_type: 'code', scope: 'openid email',
  automaticSilentRenew: true, userStore: new WebStorageStateStore({ store: window.sessionStorage }),
}) : null;
export async function token(): Promise<string | null> {
  if (localAuth) return 'local-dashboard';
  const user = await auth?.getUser();
  return user && !user.expired ? user.access_token : null;
}
export async function login() {
  if (!auth) throw new Error('Set Cognito environment variables before signing in.');
  await auth.signinRedirect();
}
export async function logout() {
  await auth?.removeUser();
  const domain = import.meta.env.VITE_COGNITO_DOMAIN;
  if (domain && clientId) window.location.assign(`${domain}/logout?client_id=${encodeURIComponent(clientId)}&logout_uri=${encodeURIComponent(window.location.origin + '/')}`);
  else window.location.reload();
}
