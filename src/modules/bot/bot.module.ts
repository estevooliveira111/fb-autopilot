import { Module } from '@nestjs/common';
import { EventEmitterModule } from '@nestjs/event-emitter';
import { BotController } from './bot.controller';
import { BotService } from './bot.service';

@Module({
  imports: [EventEmitterModule.forRoot()],
  controllers: [BotController],
  providers: [BotService],
})
export class BotModule {}
