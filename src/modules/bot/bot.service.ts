import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { EventEmitter2 } from '@nestjs/event-emitter';
import { Client, LocalAuth } from 'whatsapp-web.js';
import * as dotenv from 'dotenv';
dotenv.config();

const domain = process.env.DOMAIN || 'http://localhost';
const port = process.env.PORT || 8080;

@Injectable()
export class BotService implements OnModuleInit {
  private client: Client;
  private readonly logger = new Logger(BotService.name);

  constructor(private readonly eventEmitter: EventEmitter2) {
    this.client = new Client({

      puppeteer: {
        args: ['--no-sandbox', '--disable-setuid-sandbox'],
      },

      authStrategy: new LocalAuth(),
    });
  }

  onModuleInit() {
    this.client.on('qr', (qr) => {
      const qrCodeUrl = `${domain}:${port}/bot/qrcode`;
      this.logger.log(
        `QrCode: ${qrCodeUrl}`
      );
      this.eventEmitter.emit('qrcode.created', qr);
    });

    this.client.on('ready', () => {
      this.logger.log("You're connected successfully!");
    });

    this.client.on('message', (msg) => {
      this.logger.verbose(`${msg.from}: ${msg.body}`);
      if (msg.body.toLowerCase() === '!ping') {
        msg.reply(
          'Mensagem de boas vindas – Olá, tudo bem?  Somos a Tudo Parcelado, aqui você tem a menor taxa do mercado e te ajudamos a resolver o seu problema.',
        );
        msg.reply(
          '1- Deseja fazer uma simulação? É só mandar o valor que precisa: Ex. R$3000,00\n 2- Preciso falar com alguém agora.\n3- Quero indicar um estabelecimento parceiro'
        );
      }
    });

    this.client.initialize();
  }
}
