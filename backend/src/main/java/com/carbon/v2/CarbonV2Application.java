package com.carbon.v2;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
@MapperScan("com.carbon.v2.api.v1.mapper")
public class CarbonV2Application {
    public static void main(String[] args) {
        SpringApplication.run(CarbonV2Application.class, args);
    }
}
