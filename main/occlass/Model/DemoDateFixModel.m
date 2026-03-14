#import "DemoDateFixModel.h"

@implementation DemoDateFixModel

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary {
    return [[self alloc] initWithDictionary:dictionary];
}

- (instancetype)initWithDictionary:(NSDictionary *)dictionary {
    self = [super init];
    if (self) {
    id value_createdAt = dictionary[@"createdAt"];
    if (value_createdAt == nil || value_createdAt == [NSNull null]) {
        // skip null
    } else {
        self.createdAt = [[self class] cdx_dateFromRawValue:value_createdAt];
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
