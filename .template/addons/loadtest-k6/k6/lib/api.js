// Funções compartilhadas pelos cenários. Só usam módulos nativos do k6.
import http from 'k6/http';

export const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:8080').replace(/\/+$/, '');
// Idiomas do app, se houver (usados em rotas /:lang)
export const LANGS = ['pt', 'en'];

// Cabeçalhos extras (ex.: Cloudflare Access ao testar o homolog de fora do cluster).
const EXTRA = {};
if (__ENV.CF_ACCESS_CLIENT_ID) {
  EXTRA['CF-Access-Client-Id'] = __ENV.CF_ACCESS_CLIENT_ID;
  EXTRA['CF-Access-Client-Secret'] = __ENV.CF_ACCESS_CLIENT_SECRET || '';
}

// Em stack local o limite de requisições é por IP (cabeçalho cf-connecting-ip): com SEND_IP=sim cada visitante simulado
// usa um IP próprio. Atrás da Cloudflare (homologação) o cabeçalho é recusado com 403 (erro 1000): não se envia.
const SEND_IP = __ENV.SEND_IP === 'sim';

export function visitorIp() {
  const n = Math.floor(Math.random() * 0xffffff);
  return `10.${(n >> 16) & 255}.${(n >> 8) & 255}.${n & 255}`;
}

export function params(name, ip, extra) {
  return Object.assign(
    { headers: Object.assign(SEND_IP ? { 'cf-connecting-ip': ip } : {}, EXTRA, (extra && extra.headers) || {}), tags: { name } },
    extra && extra.redirects !== undefined ? { redirects: extra.redirects } : {},
  );
}

// 2xx e os 4xx/5xx que o contrato prevê não contam como falha em http_req_failed.
export function useContractStatuses() {
  http.setResponseCallback(http.expectedStatuses({ min: 200, max: 399 }, 503));
}

export function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}
