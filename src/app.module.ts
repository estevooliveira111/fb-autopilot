import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { BotModule } from './modules/bot/bot.module';
import { AppsModule } from './apps/apps.module';

@Module({
  imports: [BotModule, AppsModule],
  controllers: [AppController],
  providers: [AppService]
})
export class AppModule {}
