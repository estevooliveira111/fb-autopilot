import { Module } from '@nestjs/common';
import { EventEmitterModule } from '@nestjs/event-emitter';
import { BotController } from './bot.controller';
import { BotService } from './bot.service';
import { BotGateway } from './bot.gateway';

@Module({
  imports: [EventEmitterModule.forRoot()],
  controllers: [BotController],
  providers: [BotService, BotGateway],
})
export class BotModule {}
