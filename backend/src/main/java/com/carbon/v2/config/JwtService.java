package com.carbon.v2.config;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.SignatureAlgorithm;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.Map;

@Service
public class JwtService {

    private final SecretKey key;
    private final long expiresSeconds;

    public JwtService(@Value("${app.jwt.secret}") String secret,
                      @Value("${app.jwt.expires-seconds}") long expiresSeconds) {
        // HS256 至少 256-bit key；不足则通过字节扩展（开发期），生产请提供足够长度的 secret
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        this.key = Keys.hmacShaKeyFor(padToMin(bytes, 32));
        this.expiresSeconds = expiresSeconds;
    }

    public String issueToken(String subject, Map<String, Object> claims) {
        Instant now = Instant.now();
        return Jwts.builder()
                .setSubject(subject)
                .addClaims(claims)
                .setIssuedAt(Date.from(now))
                .setExpiration(Date.from(now.plusSeconds(expiresSeconds)))
                .signWith(key, SignatureAlgorithm.HS256)
                .compact();
    }

    public Claims parse(String token) {
        return Jwts.parserBuilder()
                .setSigningKey(key)
                .build()
                .parseClaimsJws(token)
                .getBody();
    }

    public long getExpiresSeconds() {
        return expiresSeconds;
    }

    private static byte[] padToMin(byte[] src, int minLen) {
        if (src.length >= minLen) return src;
        byte[] dst = new byte[minLen];
        System.arraycopy(src, 0, dst, 0, src.length);
        for (int i = src.length; i < minLen; i++) {
            dst[i] = (byte) (i * 31);
        }
        return dst;
    }
}

