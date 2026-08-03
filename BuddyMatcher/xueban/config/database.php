<?php
/**
 * 学习伙伴匹配系统 - 数据库配置文件
 * Database Configuration
 */

return [
    // 默认数据库连接
    'default' => 'sqlite',
    
    // 数据库连接配置
    'connections' => [
        // SQLite 配置（开发环境）
        'sqlite' => [
            'driver' => 'sqlite',
            'database' => __DIR__ . '/../../db.sqlite3',
            'prefix' => '',
        ],
        
        // MySQL 配置（生产环境）
        'mysql' => [
            'driver' => 'mysql',
            'host' => 'localhost',
            'port' => '3306',
            'database' => 'study_partner_system',
            'username' => 'root',
            'password' => 'your_password',
            'charset' => 'utf8mb4',
            'collation' => 'utf8mb4_unicode_ci',
            'prefix' => '',
            'strict' => true,
            'engine' => 'InnoDB',
        ],
        
        // PostgreSQL 配置
        'pgsql' => [
            'driver' => 'pgsql',
            'host' => 'localhost',
            'port' => '5432',
            'database' => 'study_partner_system',
            'username' => 'postgres',
            'password' => 'your_password',
            'charset' => 'utf8',
            'prefix' => '',
            'schema' => 'public',
            'sslmode' => 'prefer',
        ],
    ],
    
    // 数据库迁移配置
    'migrations' => [
        'table' => 'migrations',
        'path' => __DIR__ . '/../sql/migrations',
    ],
    
    // Redis 缓存配置（可选）
    'redis' => [
        'client' => 'predis',
        'default' => [
            'host' => '127.0.0.1',
            'password' => null,
            'port' => 6379,
            'database' => 0,
        ],
        'cache' => [
            'host' => '127.0.0.1',
            'password' => null,
            'port' => 6379,
            'database' => 1,
        ],
    ],
];
