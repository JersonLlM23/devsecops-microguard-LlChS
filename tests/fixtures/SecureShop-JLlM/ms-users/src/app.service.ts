import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello(): string {
    return 'Hello World!';
  }
}

// Validacion escenario E01: flujo limpio feature -> dev

// E10: verificacion de remediacion en ms-users
