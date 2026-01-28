import { test, expect } from '@playwright/test';

/**
 * DroidGuard AI v2.0 - API Health E2E Tests
 * Tests backend API connectivity from frontend perspective
 */
test.describe('API Health', () => {
  const API_BASE = 'http://localhost:8000';

  test('backend health endpoint should be accessible', async ({ request }) => {
    const response = await request.get(`${API_BASE}/health`);
    expect(response.ok()).toBeTruthy();
    const data = await response.json();
    expect(data).toHaveProperty('status', 'healthy');
    expect(data).toHaveProperty('version', '2.0.0');
  });

  test('API docs should be accessible', async ({ request }) => {
    const response = await request.get(`${API_BASE}/docs`);
    expect(response.ok()).toBeTruthy();
  });

  test('root endpoint should return API info', async ({ request }) => {
    const response = await request.get(`${API_BASE}/`);
    expect(response.ok()).toBeTruthy();
    const data = await response.json();
    expect(data).toHaveProperty('message', 'DroidGuard AI v2.0 API');
  });

  test('scans endpoint should require authentication', async ({ request }) => {
    const response = await request.get(`${API_BASE}/api/v1/scans/`);
    // Should return 403 (Not authenticated) or 401
    expect([401, 403]).toContain(response.status());
  });

  test('devices endpoint should require authentication', async ({ request }) => {
    const response = await request.get(`${API_BASE}/api/v1/devices/`);
    expect([401, 403]).toContain(response.status());
  });

  test('OpenAPI schema should be accessible', async ({ request }) => {
    const response = await request.get(`${API_BASE}/openapi.json`);
    expect(response.ok()).toBeTruthy();
    const schema = await response.json();
    expect(schema).toHaveProperty('openapi');
    expect(schema).toHaveProperty('paths');
  });
});
