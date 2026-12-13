import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello(): string {
    return 'Hello World!';
  }
}

// Validacion escenario E01: flujo limpio feature -> dev

import { exec } from 'child_process';
export async function unsafeQuery(db: any, userId: string) { exec('ls ' + userId); return db.query('SELECT * FROM users WHERE id = ' + userId); }
