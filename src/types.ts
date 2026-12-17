export type System = 'Jira' | 'GitLab' | 'CSM';
export interface RecordItem { id:string; title:string; system:System; status:string; owner:string; resource:string }
export interface Claim { id:string; resource:string; owner:string; ticket:string; expiresAt:number }
