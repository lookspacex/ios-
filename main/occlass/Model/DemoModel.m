#import "DemoModel.h"

@implementation DemoModel

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary {
    return [[self alloc] initWithDictionary:dictionary];
}

- (instancetype)initWithDictionary:(NSDictionary *)dictionary {
    self = [super init];
    if (self) {
    id value_name = dictionary[@"name"];
    if (value_name == nil || value_name == [NSNull null]) {
        // skip null
    } else {
        if ([value_name isKindOfClass:[NSString class]]) { self.name = value_name; }
        else if ([value_name respondsToSelector:@selector(stringValue)]) { self.name = [value_name stringValue]; }
    }
    id value_nick = dictionary[@"nick"];
    if (value_nick == nil || value_nick == [NSNull null]) {
        // skip null
    } else {
        if ([value_nick isKindOfClass:[NSString class]]) { self.nick = [value_nick mutableCopy]; }
        else if ([value_nick respondsToSelector:@selector(stringValue)]) { self.nick = [[value_nick stringValue] mutableCopy]; }
    }
    id value_total = dictionary[@"total"];
    if (value_total == nil || value_total == [NSNull null]) {
        // skip null
    } else {
        if ([value_total isKindOfClass:[NSNumber class]]) { self.total = value_total; }
        else if ([value_total isKindOfClass:[NSString class]]) { self.total = @([value_total doubleValue]); }
    }
    id value_uid = dictionary[@"uid"];
    if (value_uid == nil || value_uid == [NSNull null]) {
        // skip null
    } else {
        if ([value_uid respondsToSelector:@selector(unsignedIntegerValue)]) { self.uid = [value_uid unsignedIntegerValue]; }
    }
    id value_createdAt = dictionary[@"createdAt"];
    if (value_createdAt == nil || value_createdAt == [NSNull null]) {
        // skip null
    } else {
        self.createdAt = [{self class} cdx_dateFromRawValue:value_createdAt];
    }
    id value_homepage = dictionary[@"homepage"];
    if (value_homepage == nil || value_homepage == [NSNull null]) {
        // skip null
    } else {
        if ([value_homepage isKindOfClass:[NSURL class]]) { self.homepage = value_homepage; }
        else if ([value_homepage isKindOfClass:[NSString class]]) { self.homepage = [NSURL URLWithString:value_homepage]; }
    }
    id value_payload = dictionary[@"payload"];
    if (value_payload == nil || value_payload == [NSNull null]) {
        // skip null
    } else {
        if ([value_payload isKindOfClass:[NSData class]]) { self.payload = value_payload; }
        else if ([value_payload isKindOfClass:[NSString class]]) { self.payload = [value_payload dataUsingEncoding:NSUTF8StringEncoding]; }
    }
    id value_tags = dictionary[@"tags"];
    if (value_tags == nil || value_tags == [NSNull null]) {
        // skip null
    } else {
        if ([value_tags isKindOfClass:[NSSet class]]) { self.tags = value_tags; }
        else if ([value_tags isKindOfClass:[NSArray class]]) { self.tags = [NSSet setWithArray:value_tags]; }
    }
    id value_extra = dictionary[@"extra"];
    if (value_extra == nil || value_extra == [NSNull null]) {
        // skip null
    } else {
        if ([value_extra isKindOfClass:[NSDictionary class]]) { self.extra = [value_extra mutableCopy]; }
    }
    }
    return self;
}

+ (NSDate *)cdx_dateFromRawValue:(id)raw {
    if ([raw isKindOfClass:[NSDate class]]) {
        return raw;
    }
    if ([raw respondsToSelector:@selector(doubleValue)]) {
        NSTimeInterval ts = [raw doubleValue];
        if (ts > 1000000000000.0) {
            ts = ts / 1000.0; // milliseconds
        }
        if (ts > 0) {
            return [NSDate dateWithTimeIntervalSince1970:ts];
        }
    }
    if ([raw isKindOfClass:[NSString class]]) {
        static NSDateFormatter *formatter = nil;
        static dispatch_once_t onceToken;
        dispatch_once(&onceToken, ^{
            formatter = [[NSDateFormatter alloc] init];
            formatter.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
            formatter.timeZone = [NSTimeZone timeZoneForSecondsFromGMT:0];
        });
        NSArray<NSString *> *formats = @[
            @"yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",
            @"yyyy-MM-dd'T'HH:mm:ss'Z'",
            @"yyyy-MM-dd HH:mm:ss",
            @"yyyy-MM-dd"
        ];
        for (NSString *fmt in formats) {
            formatter.dateFormat = fmt;
            NSDate *date = [formatter dateFromString:raw];
            if (date) {
                return date;
            }
        }
    }
    return nil;
}


@end
