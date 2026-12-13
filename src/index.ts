import { DurableObject } from 'cloudflare:workers';
import { handle, type Env } from './handler';
import { connector, reconcile } from './issues';
import { reconcilePulls } from './pulls';
import { WaitHub } from './wait';
import { RenderHub } from './render';
import { OpsGuardState, alertSweep } from './ops';
import { recoverOutbox, pruneIdempotency, PERSONAL_SOURCE_REPOS } from './core';
import { reconcileAudit } from './auth';
import { expireTokenOverlaps } from './token-admin';
import { retainAudit } from './audit';
export default { fetch: handle, scheduled: (_event: ScheduledController, env: Env, ctx: ExecutionContext) => {
  ctx.waitUntil((async()=>{
    const {results}=await env.DB.prepare('SELECT DISTINCT tenant_id,namespace_id,repo FROM issue_heads UNION SELECT DISTINCT tenant_id,namespace_id,repo FROM pull_heads UNION SELECT DISTINCT tenant_id,namespace_id,repo FROM issue_invalidation_epochs').all<{tenant_id:string;namespace_id:string;repo:string}>();
    const scopes=new Map(results.map(row=>[JSON.stringify(row),row]));
    const root={tenant_id:connector.tenantId,namespace_id:connector.namespaceId,repo:'ariaxhan/fleet-mcp'};
    scopes.set(JSON.stringify(root),root);
    for(const {tenant_id,namespace_id,repo} of scopes.values()) {
      if(!PERSONAL_SOURCE_REPOS.includes(repo)) continue;
      const caller={...connector,tenantId:tenant_id,namespaceId:namespace_id,sourceRepos:[repo]};
      const outcomes=await Promise.allSettled([reconcile(env,caller,repo,true),reconcilePulls(env,caller,repo)]);
      for(const result of outcomes) if(result.status==='rejected') console.error('github_reconciliation_failed',repo);
    }
  })());
  ctx.waitUntil(alertSweep(env));
  ctx.waitUntil(Promise.all([recoverOutbox(env, new Date()), reconcileAudit(env, new Date()), expireTokenOverlaps(env, new Date()), retainAudit(env, new Date()), pruneIdempotency(env, new Date())]));
} };
export class FleetWait extends DurableObject<Env> {
  private hub = new WaitHub(this.ctx.storage, this.env);
  async fetch(request: Request): Promise<Response> { return this.hub.fetch(request); }
  async alarm() { await this.hub.alarm(); }
}
export class HandoffCoordinator extends DurableObject<Env> {
  async fetch(): Promise<Response> { return Response.json({ stage: 'scaffold' }); }
}

export class RenderCoordinator extends DurableObject<Env> {
  private hub = new RenderHub(this.ctx, this.env);
  async fetch(request: Request): Promise<Response> { return this.hub.fetch(request); }
  async alarm() { await this.hub.alarm(); }
}

export class OpsGuard extends DurableObject<Env> {
  private state = new OpsGuardState();
  async fetch(request: Request): Promise<Response> {
    return Response.json(this.state.handle(new URL(request.url).pathname, await request.json()));
  }
}
