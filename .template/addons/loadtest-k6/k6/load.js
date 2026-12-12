// Carga crescente sobre as rotas do app. Adapte ROTAS e o corpo das escritas ao projeto.
// Perfis (PROFILE): ci (padrão, curto, reprova por limite) e stress (acha o ponto de quebra, só observa).
import http from 'k6/http';
import { check } from 'k6';
import { BASE_URL, params, pick, useContractStatuses, visitorIp } from './lib/api.js';

const PROFILE = __ENV.PROFILE || 'ci';

// Rotas de leitura e o peso de cada uma (soma 1). TROQUE pelas do projeto.
const ROTAS = [
  { nome: 'GET /', caminho: '/', peso: 0.7 },
  { nome: 'GET /ready', caminho: '/ready', peso: 0.3 },
];

const PROFILES = {
  ci: {
    startRate: 5,
    maxVUs: 100,
    stages: [
      { target: 30, duration: '20s' },
      { target: 30, duration: '30s' },
      { target: 60, duration: '20s' },
      { target: 0, duration: '5s' },
    ],
    thresholds: {
      http_req_failed: ['rate<0.01'],
      http_req_duration: ['p(95)<500'],
      checks: ['rate>0.99'],
    },
  },
  stress: {
    startRate: 20,
    maxVUs: 1000,
    stages: [
      { target: 100, duration: '1m' },
      { target: 200, duration: '1m' },
      { target: 400, duration: '1m' },
      { target: 800, duration: '1m' },
      { target: 0, duration: '20s' },
    ],
    thresholds: {},
  },
};
const cfg = PROFILES[PROFILE] || PROFILES.ci;

export const options = {
  scenarios: {
    carga: {
      executor: 'ramping-arrival-rate',
      startRate: cfg.startRate,
      timeUnit: '1s',
      preAllocatedVUs: 20,
      maxVUs: cfg.maxVUs,
      stages: cfg.stages,
    },
  },
  thresholds: cfg.thresholds,
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

useContractStatuses();

export default function () {
  const ip = visitorIp();
  let roll = Math.random();
  const rota = ROTAS.find((r) => (roll -= r.peso) < 0) || pick(ROTAS);
  const res = http.get(`${BASE_URL}${rota.caminho}`, params(rota.nome, ip));
  check(res, { [`${rota.nome} 200`]: (r) => r.status === 200 });
}
