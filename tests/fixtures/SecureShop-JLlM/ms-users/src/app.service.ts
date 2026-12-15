import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello(): string {
    return 'Hello World!';
  }
}

// Validacion escenario E01: flujo limpio feature -> dev

const vulnSql = "SELECT * FROM users WHERE id = '" + req.params.id + "'";
