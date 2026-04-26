package com.carbon.v2.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;

@Configuration
public class SecurityConfig {

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http, JwtAuthenticationFilter jwtFilter) throws Exception {
        http
                .cors().and()
                .csrf().disable()
                // JWT 无状态鉴权：不使用 Session，避免在容器/多实例下引入会话粘滞与共享存储复杂度
                .sessionManagement().sessionCreationPolicy(SessionCreationPolicy.STATELESS)
                .and()
                .authorizeRequests()
                .antMatchers("/api/v1/health").permitAll()
                // 登录/注册等认证相关接口必须匿名可访问
                .antMatchers("/api/v1/auth/**").permitAll()
                // 注册页“检查账号是否可用”属于公共能力：不需要登录态
                .antMatchers(HttpMethod.GET, "/api/v1/users/check").permitAll()
                .antMatchers("/api/v1/portal/**").permitAll()
                .antMatchers("/operator-records/**", "/api/v1/operator-records/**").authenticated()
                .antMatchers("/api/v1/admin/**").hasAuthority("ROLE_ADMIN")
                // 门户业务接口：前端未统一带 JWT，匿名可访问（后续可按模块收紧）
                .antMatchers("/crop/**", "/crops/**", "/carbon/**", "/knowledge/**",
                        "/relation/**", "/path/**", "/qa/**", "/prediction/**",
                        "/agent/**", "/knowledge/graph/**",
                        "/api/v1/crop/**", "/api/v1/crops/**", "/api/v1/carbon/**", "/api/v1/knowledge/**",
                        "/api/v1/relation/**", "/api/v1/path/**", "/api/v1/qa/**", "/api/v1/prediction/**",
                        "/api/v1/agent/**", "/api/v1/knowledge/graph/**",
                        "/api/v1/operators/**")
                .permitAll()
                .anyRequest().authenticated()
                .and()
                .addFilterBefore(jwtFilter, UsernamePasswordAuthenticationFilter.class);
        return http.build();
    }

    @Bean
    public PasswordEncoder passwordEncoder() {
        // BCrypt 自带 salt，适合密码 hash；不要用可逆加密或纯 SHA
        return new BCryptPasswordEncoder();
    }
}
