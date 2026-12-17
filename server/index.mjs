import express from 'express';
import { DatabaseSync } from 'node:sqlite';
import { randomUUID } from 'node:crypto';
import { z } from 'zod';
const db = new DatabaseSync('workhub.sqlite');
db.exec('PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, resource TEXT UNIQUE NOT NULL, owner TEXT NOT NULL, ticket TEXT NOT NULL, expiresAt INTEGER NOT NULL)');
const app = express();
app.use(express.json({limit:'16kb'}));
const resourceKey = value => value.trim().toLowerCase().replace(/\s+/g,' ');
const clean = () => db.prepare('DELETE FROM claims WHERE expiresAt <= ?').run(Date.now());
const list = () => {clean(); return db.prepare('SELECT * FROM claims ORDER BY expiresAt DESC').all()};
const claimSchema = z.object({resource:z.string().trim().min(2).max(200),owner:z.string().trim().min(1).max(80),ticket:z.string().max(80).default('')});
app.get('/api/claims',(_,res)=>res.json(list()));
app.post('/api/claims',(req,res)=>{
 const parsed=claimSchema.safeParse(req.body); if(!parsed.success)return res.status(400).json({error:'Invalid claim'});
 clean(); const {resource,owner,ticket}=parsed.data; const key=resourceKey(resource);
 const claim={id:randomUUID(),resource:key,owner,ticket,expiresAt:Date.now()+7200000};
 try {db.prepare('INSERT INTO claims VALUES (?,?,?,?,?)').run(claim.id,key,owner,ticket,claim.expiresAt);res.status(201).json(claim)}
 catch {res.status(409).json({error:'Resource already claimed',claim:db.prepare('SELECT * FROM claims WHERE resource=?').get(key)})}
});
app.post('/api/check',(req,res)=>{const key=resourceKey(String(req.body.resource??'')); if(!key)return res.status(400).json({error:'Resource required'});clean();res.json({claim:db.prepare('SELECT * FROM claims WHERE resource=?').get(key)??null})});
app.delete('/api/claims/:id',(req,res)=>{db.prepare('DELETE FROM claims WHERE id=?').run(req.params.id);res.status(204).end()});
app.post('/api/claims/:id/renew',(req,res)=>{clean();const result=db.prepare('UPDATE claims SET expiresAt=? WHERE id=?').run(Date.now()+7200000,req.params.id);res.status(result.changes?200:404).json({ok:!!result.changes})});
app.use(express.static('dist'));
app.listen(4174,'127.0.0.1',()=>console.log('WorkHub API on http://127.0.0.1:4174'));
