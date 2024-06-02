import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello(): { message: string } {
    return { message: 'Se quiser sim mano, se quiser sim...' };
  }
}
